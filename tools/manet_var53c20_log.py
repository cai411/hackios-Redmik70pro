"""Check the work posted by a completed real base layer, in a single boot copy."""
from pathlib import Path
import re,sys
from manet_var53c19_log import (check as boot, HEADER, DONE, SLEEP, stop_profile, STATE,
    DETACHED, WAKE, RESTORE, frames, render, trace)

def live_hashes():
    for i in range(32):
        x=(370+53*i)%760
        row=[0xff2655b0+i]*828
        row[x:x+64]=[0xffe44c27]*64
        h=2166136261
        for y in range(32):
            if y==31:row[-1]=0xff2873dc
            for v in row+list(range(0xa5cc0000+y*4,0xa5cc0004+y*4)):
                h=((h^v)*16777619)&0xffffffff
        yield h

def check(text,*,prewarm=False,on_first=False,link=False,late_pair=False):
    out=dict(verified=False,desktop_composition=False)
    prefix='manet-gpu: '+HEADER
    for piece in reversed(text.replace(r'\n','\n').split(prefix)[1:]):
        if 'manet-gpu: c20 complete=' not in piece or 'manet-frame: shown=' not in piece:continue
        out['boot']=boot(prefix+piece)
        if not out['boot']['verified']:continue
        break
    else:return out
    s=piece.split('manet-gpu: '+DONE,1)[1]
    done=re.search(r'manet-gpu: c20 complete=1 idle=1 irq=0 latest=(\d+)\b',s)
    if not done:return out
    s=s[:done.end()]
    window=s.find('manet-gpu: c25b window=1 wait_pair=1')
    scope=s[window:] if on_first and window>=0 else s
    valid=re.search(r'manet-frame: shown=([1-9]\d*) layers=([0-9a-f]+) graphics=1 base=([1-9]\d*) at=(\d+)',scope)
    if not valid or not int(valid[2],16)&1:return out
    first=int(valid[1])
    armed=s.find('manet-gpu: c20 armed=1')
    start=s.find('manet-gpu: c20 worker=1')
    if link:
        trigger=s.find('manet-gpu: c27 trigger=1 first=0')
        first_at=len(s)-len(scope)+valid.start()
        pair=s.find(f'manet-gpu: c24a pair={first} fallback=0')
        if not 0<=armed<trigger<start<first_at<pair:return out
        ready=re.search(r'manet-gpu: c24a ready=1 pair_before=(\d+)\b',s)
        if not ready or not start<ready.start()<pair:return out
        if int(ready[1]) and not (late_pair and int(ready[1])==first and first_at<ready.start()):return out
        prewarm=True
    elif on_first:
        if window>=0 and not armed<window<start:return out
        offset=len(s)-len(scope)
        ready=re.search(fr'manet-gpu: c24a ready=1 pair_before=(0|{first})\b',s)
        if not ready or not 0<=armed<offset+valid.start()<start<ready.start()<s.find(f'manet-gpu: c24a pair={first} fallback=0'):return out
        if f'manet-gpu: c20 worker=1 shown={first} previous=3 idle=1' not in s:prewarm=True
        elif int(ready[1])!=first:return out
    elif prewarm:
        if not 0<=armed<start<s.find('manet-gpu: c24a ready=1 pair_before=0')<valid.start()<s.find(f'manet-gpu: c24a pair={first} fallback=0'):return out
    elif not 0<=armed<valid.start()<start:return out
    rows=re.findall(r'manet-gpu: ([^\r\n]+)',s)
    events=[v for v in rows if v.startswith(('c20 ','c19 ','c18 ','c17','c16 ','c15a ',
        'b5f cm3_reset=','b5u start=','c1 setup=','c1 dma=','b5f reset=','b5f end ','b5f state '))]
    expected=['c20 armed=1',f'c20 worker=1 shown={0 if prewarm else first} previous=3 idle=1',
        'c19 submit=4 bg=0xff2655b0 previous=3']+RESTORE+WAKE+[
        r'c16 wake=1 retained=\w+ init=0x100 hfi=0x1/0x1','c16 staged=1 init=0 hfi=0/0x1 ctrl=0x1 gfx=0x3',
        'c16 pass=4 release=1','b5f cm3_reset=0 init=0x100 ready=1 hfi_before=0x1',
        'c16 query=1 echo=0xa0030c value=0x1',
        'b5u start=1 alloc=0 next=0x60040000 cmd=224/224 msg=20/20 gx_off=1',
        'c1 setup=1','c1 dma=1 value=0xa7500004','b5f reset=1 hfi=1 ack=1 value=0x1 status=0x1']+SLEEP+stop_profile(events)+[
        r'c20 returned=1 done=4 busy=0 failed=0 detached=1 shown=\d+',DETACHED,STATE,
        r'c20 complete=1 idle=1 irq=0 latest=\d+']
    if len(events)!=len(expected) or not all(re.fullmatch(p,v) for p,v in zip(expected,events)):
        out['events']=events
        return out
    returned=int(events[-4].split('shown=')[1])
    if not first<=returned<=int(done[1]):return out
    indexes=[j for j,v in enumerate(rows) if v.startswith('c14 frame=')]
    if len(indexes)!=32 or indexes[-1]>=rows.index(events[-4]):return out
    for j,new,old in zip(indexes,live_hashes(),frames()):
        if f' hash={new:#x} ' not in rows[j]:return out
        rows[j]=rows[j].replace(f'hash={new:#x}',f'hash={old:#x}')
    r=render(trace([HEADER,*rows]))
    out.update(trigger=first,at_return=returned,latest=int(done[1]),frames=r['frames'],fences=r['fences'],
               verified=r['prepared'] and r['wrapped'] and r['frames']==32 and r['fences']==69)
    return out
if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(result)
    sys.exit(int(not result['verified']))
