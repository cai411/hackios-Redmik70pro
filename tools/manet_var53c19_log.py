"""Three independent submissions in one driver lifetime."""
import re,sys
from pathlib import Path
from manet_var53c18_log import RESTORE,STOP,WAKE,HEADER,DETACHED,trace,hashes
from manet_var53c16_log import frames,warm_frames
from manet_var53c15_log import check as render

PROBE='c19 probe_returned=1 tickets=0 held=1 pool=17'
DONE='c19 client_returned=1 done=3 online=1 busy=0 failed=0'
SLEEP=['c15a begin=1 status=0x1000000 busy=0 ack=0',
       'c15a end=1 hit=1 reply=0x1 req=0 status=0x1010006 busy=0x1 valid=1',
       'c15a cycle=1 reset=1 off=1 req=0 rsc=0x1010006 busy=0x1 hold=1']
STATE='b5f state ctrl=0 global=0 cb=0x400 irq=0 route=0x20000 halt=0 ack=0x3 cm3=0x1'
def stop_profile(events):
    # 0xb adds an observed ACK=0 to 0xa's ACK=1/3. Both bits were low.
    # Require the matching low mask and client flag as a single profile.
    if 'c17 samples=4096 seen=0xb base=0x3' in events:
        return [v.replace('seen=0xa','seen=0xb').replace('low=0x2','low=0x3')
                 .replace('client_level_only=1','client_level_only=0') for v in STOP]
    return STOP

def check(text):
    out=dict(verified=False,passes=[],pages_released=False)
    for piece in reversed(text.replace(r'\n','\n').split('manet-gpu: '+HEADER)[1:]):
        rows=re.findall(r'manet-gpu: ([^\r\n]+)',piece)
        if DONE in rows:
            rows=rows[:rows.index(DONE)+1]
            break
    else:return out
    if rows.count(PROBE)!=1 or rows[-3:]!=[DETACHED,STATE,DONE]:return out
    rows=rows[rows.index(PROBE)+1:-3]
    starts=[i for i,v in enumerate(rows) if v.startswith('c19 submit=')]
    if len(starts)!=3 or starts[0]!=0:return out
    starts.append(len(rows))
    for n,(bg,echo,digest) in enumerate(zip((0xff112030,0xff914060,0xff3870a0),
           (0x10030c,0x80030c,0x90030c),(frames,warm_frames,hashes))):
        part=rows[starts[n]:starts[n+1]]
        t=n+1
        events=[v for v in part if v.startswith(('c19 ','c18 ','c17','c16 ','c15a ',
            'b5f cm3_reset=','b5u start=','c1 setup=','c1 dma=','b5f reset='))]
        expected=[f'c19 submit={t} bg={bg:#x} previous={n}']
        if n==2:expected+=RESTORE
        if n:expected+=WAKE+[r'c16 wake=1 retained=\w+ init=0x100 hfi=0x1/0x1',
                               'c16 staged=1 init=0 hfi=0/0x1 ctrl=0x1 gfx=0x3']
        expected+=[f'c16 pass={t} release=1','b5f cm3_reset=0 init=0x100 ready=1 hfi_before=0x1',
                   f'c16 query=1 echo={echo:#x} value=0x1',
                   'b5u start=1 alloc=0 next=0x60040000 cmd=224/224 msg=20/20 gx_off=1',
                   'c1 setup=1',f'c1 dma=1 value=0xa750000{t}',
                   'b5f reset=1 hfi=1 ack=1 value=0x1 status=0x1']+SLEEP
        if n:expected+=stop_profile(events)
        expected+=[f'c19 returned={t} busy=0 sleep=1 detached={int(bool(n))}',
                   f'c19 idle={t} duplicate_rejected=1 reset=1 gx_off=1']
        if len(events)!=len(expected) or not all(re.fullmatch(p,v) for p,v in zip(expected,events)):
            out['events']=events
            return out
        idx=[i for i,v in enumerate(part) if v.startswith('c14 frame=')]
        if len(idx)!=32 or idx[-1]>=part.index(expected[-2]):return out
        for i,new,old in zip(idx,digest(),frames()):
            if f' hash={new:#x} ' not in part[i]:return out
            part[i]=part[i].replace(f'hash={new:#x}',f'hash={old:#x}')
        result=render(trace([HEADER,*part]))
        if not result['prepared'] or result['fences']!=69 or not result['wrapped']:return out
        out['passes'].append(dict(ticket=t,frames=32,fences=69,sleep=True,detached=bool(n)))
    out['verified']=True
    return out
if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(result)
    sys.exit(int(not result['verified']))
