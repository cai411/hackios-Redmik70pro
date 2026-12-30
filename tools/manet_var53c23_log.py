"""Bind three retired pairs to a single fourth wake and two display notifications."""
from pathlib import Path
import re,sys
from manet_var53c20_log import check as worker,HEADER

def check(text,*,stream=None,prewarm=False):
    prefix='manet-gpu: '+HEADER
    for part in reversed(text.replace(r'\n','\n').split(prefix)[1:]):
        end=re.search(r'manet-gpu: c20 complete=[^\r\n]*',part)
        if not end:continue
        part=part[:end.end()]
        rows=re.findall(r'manet-gpu: ([^\r\n]+)',part)
        extra={}
        summary='c23'
        if stream:
            extra=stream(part,rows)
            if not extra:continue
            rows=[r for r in rows if not r.startswith('c24 ') or r.startswith('c24 pairs=')]
            summary='c24'
        ii=[i for i,r in enumerate(rows) if r.startswith(('c23 ',summary+' pairs='))]
        if len(ii)!=9:continue
        i=ii[0]
        if not i or ii!=[i+x for x in (0,1,2,3,5,6,7,8,9)] or i+10>=len(rows):continue
        if 'c1 dma=1 value=0xa7500004' not in rows[:i]:continue
        if not all(rows[i+k].startswith(f'c1 fence={n} actual={n} r={p} w={p} ') for k,n,p in ((-1,4,40),(4,5,382),(10,7,665))):continue
        early=part.split('manet-gpu: c24a pair=' if prewarm else 'manet-gpu: c20 worker=',1)[0]
        frames=re.findall(r'manet-frame: shown=(\d+) layers=([0-9a-f]+) graphics=1 base=([1-9]\d*) at=(\d+)',early)
        if len(frames)<2 or int(frames[1][0])!=int(frames[0][0])+1 or int(frames[1][3])<=int(frames[0][3]):continue
        slots=[]
        for j,(f,l,sid,_) in enumerate(frames[:2]):
            m=re.fullmatch(fr'c23 slot={j} shown={f} sid={sid} stride=(\d+) capture=(\d+)',rows[ii[6+j]])
            if not m or not int(l,16)&1 or int(m[1])<3312 or int(m[1])%4 or not 0<int(m[2])<=45000000000:break
            slots.append(dict(shown=int(f),sid=int(sid),capture_us=int(m[2])/1000))
        if len(slots)!=2:continue
        batches=[]
        for b,(height,mid,pos,marks) in enumerate(((16,213,266,'0x2301/0x2302'),(8,295,324,'0x2303/0x2304'),(8,353,382,'0x2305/0x5'))):
            m=re.fullmatch(fr'c23 batch={b} rows={height} mid={mid} end={pos} marks={marks} pending=([01]) errors=0 kept=0 pad=0 guards=0',rows[ii[2*b]])
            t=re.fullmatch(fr'c23 ns={b} stage=(\d+) post=(\d+) retired=(\d+) verify=(\d+)',rows[ii[2*b+1]])
            if not m or not t:break
            ns=list(map(int,t.groups()))
            if min(ns)<=0 or max(ns)>45000000000 or ns[1]>ns[2]:break
            batches.append(dict(rows=height,pending=bool(int(m[1])),us=dict(zip(('stage','post','retired','verify'),[x/1000 for x in ns]))))
        raw=26496+6624*len(extra.get('live',[]))
        m=re.fullmatch(fr'{summary} pairs=3 jobs=6 raw={raw} transformed={52992-raw} changed=(\d+)',rows[ii[8]])
        if len(batches)!=3 or not m or int(m[1])>13248:continue
        out=worker(prefix+part,prewarm=prewarm)
        if not out['verified'] or out['trigger']!=slots[0]['shown'] or out['at_return']<slots[1]['shown']:continue
        if stream and (extra['live'][-1]['shown']>out['at_return'] or extra['live'][0]['shown']<=slots[1]['shown']):continue
        return dict(out,slots=slots,batches=batches,raw=raw,transformed=52992-raw,changed=int(m[1]),errors=0,**extra)
    return dict(verified=False,desktop_composition=False)

if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(result)
    sys.exit(int(not result['verified']))
