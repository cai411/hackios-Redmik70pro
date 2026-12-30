"""Check nine retired pairs and alternating live slots within one wake."""
from manet_var53c24_log import stream
from pathlib import Path
import re,sys
from manet_var53c20_log import check as worker,HEADER

def check(text,*,predraw=False,link=False,late_pair=False):
    prefix='manet-gpu: '+HEADER
    for part in reversed(text.replace(r'\n','\n').split(prefix)[1:]):
        end=re.search(r'manet-gpu: c20 complete=[^\r\n]*',part)
        if not end:continue
        part=part[:end.end()]
        rows=re.findall(r'manet-gpu: ([^\r\n]+)',part)
        controls=[i for i,r in enumerate(rows) if r.startswith('c24a ')]
        if len(controls)!=2:continue
        a,b=controls
        if b!=a+1 or b+1>=len(rows) or not rows[b+1].startswith('c23 batch=0 '):continue
        if not rows[a].startswith('c24a ready=1 ') or not rows[b].endswith(' fallback=0'):continue
        extra=stream(part,rows,loop=True,predraw=predraw)
        if not extra:continue
        rows=[r for r in rows if not r.startswith(('c24 ','c24a '))]
        summary='c25'
        ii=[i for i,r in enumerate(rows) if r.startswith(('c23 ',summary+' pairs='))]
        if len(ii)!=21:continue
        i=ii[0]
        if not i or ii!=[i+x for x in (*range(16),*range(17,22))] or i+22>=len(rows):continue
        if 'c1 dma=1 value=0xa7500004' not in rows[:i]:continue
        if not all(rows[i+k].startswith(f'c1 fence={n} actual={n} r={p} w={p} ') for k,n,p in ((-1,4,40),(16,5,382),(22,7,665))):continue
        early=part.split('manet-gpu: c24a pair=',1)[0]
        if 'manet-gpu: c25b window=' in early:
            if early.count('manet-gpu: c25b window=1 wait_pair=1')!=1:continue
            early=early.split('manet-gpu: c25b window=1 wait_pair=1')[1]
        frames=re.findall(r'manet-frame: shown=(\d+) layers=([0-9a-f]+) graphics=1 base=([1-9]\d*) at=(\d+)',early)
        if len(frames)<2 or int(frames[1][0])!=int(frames[0][0])+1 or int(frames[1][3])<=int(frames[0][3]):continue
        slots=[]
        for j,(f,l,sid,_) in enumerate(frames[:2]):
            m=re.fullmatch(fr'c23 slot={j} shown={f} sid={sid} stride=(\d+) capture=(\d+)',rows[ii[18+j]])
            if not m or not int(l,16)&1 or int(m[1])<3312 or int(m[1])%4 or not 0<int(m[2])<=45000000000:break
            slots.append(dict(shown=int(f),sid=int(sid),capture_us=int(m[2])/1000))
        if len(slots)!=2:continue
        batches=[]
        for b in range(9):
            pos=206+22*b
            height,mid=(8,pos-11) if b else (16,189)
            marks=f'{0x2301+2*b:#x}/{5 if b==8 else 0x2302+2*b:#x}'
            m=re.fullmatch(fr'c23 batch={b} rows={height} mid={mid} end={pos} marks={marks} pending=([01]) errors=0 kept=0 pad=0 guards=0',rows[ii[2*b]])
            t=re.fullmatch(fr'c23 ns={b} stage=(\d+) post=(\d+) retired=(\d+) verify=(\d+)',rows[ii[2*b+1]])
            if not m or not t:break
            ns=list(map(int,t.groups()))
            if min(ns)<=0 or max(ns)>45000000000 or ns[1]>ns[2]:break
            batches.append(dict(rows=height,pending=bool(int(m[1])),us=dict(zip(('stage','post','retired','verify'),[x/1000 for x in ns]))))
        raw=26496+6624*len(extra.get('live',[]))
        m=re.fullmatch(fr'{summary} pairs=9 jobs=18 raw={raw} transformed={132480-raw} changed=(\d+)',rows[ii[20]])
        if len(batches)!=9 or not m or int(m[1])>13248:continue
        out=worker(prefix+part,on_first=True,link=link,late_pair=late_pair)
        if not out['verified'] or out['trigger']!=slots[0]['shown'] or out['at_return']<slots[1]['shown']:continue
        if (extra['live'][-1]['shown']>out['at_return'] or extra['live'][0]['shown']<=slots[1]['shown']):continue
        return dict(out,slots=slots,batches=batches,raw=raw,transformed=132480-raw,changed=int(m[1]),errors=0,**extra)
    return dict(verified=False,desktop_composition=False)

if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(result)
    sys.exit(int(not result['verified']))
