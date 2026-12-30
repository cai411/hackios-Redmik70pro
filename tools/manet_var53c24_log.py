"""Bind additional display frames to the batches that consumed them."""
from pathlib import Path
import re,sys
from manet_var53c23_log import check as batches

def stream(part,rows,loop=False,predraw=False):
    ii=[i for i,r in enumerate(rows) if r.startswith('c24 ')]
    if loop:
        if len(ii) not in range(3,18,2):return
        ii.append(len(rows))
    elif len(ii) not in (4,6) or not rows[ii[-1]].startswith('c24 pairs='):return
    n=len(ii)//2-1
    end=re.fullmatch(fr'c24 consumed={n} drops=(\d+) closing=([0-5])',rows[ii[-2]])
    if not end or not rows[ii[-2]+1].startswith('c23 slot=0 '):return
    live=[]
    for j in range(n):
        i=ii[j*2]
        m=re.fullmatch(r'c24 live=([1-8]) slot=([01]) shown=(\d+) sid=([1-9]\d*) phase=([0-8]) delta=(\d+)',rows[i])
        if not m or (int(m[2])!=j%2 if loop else int(m[1])!=int(m[2])+1) or int(m[6])>6624:return
        b,slot,f,sid,phase,delta=map(int,m.groups())
        if live and (b<=live[-1]['batch'] or f<=live[-1]['shown']):return
        if ii[j*2+1]!=i+1 or not rows[i-1].startswith(f'c23 ns={b} '):return
        t=re.fullmatch(fr'c24 ns={b} present=(\d+) queue=(\d+) retire=(\d+) checked=(\d+)',rows[i+1])
        if not t:return
        pres,q,r,c=map(int,t.groups())
        stage=re.search(r'stage=(\d+) post=\d+ retired=(\d+) verify=(\d+)',rows[i-1])
        if not stage:return
        a,d,v=map(int,stage.groups())
        if not pres or r!=pres+q+a+d or not r+v<=c<=45000000000:return
        frames=re.findall(fr'manet-frame: shown={f} layers=([0-9a-f]+) graphics=1 base={sid} at=\d+',part if predraw else part.split('manet-gpu: '+rows[i],1)[0])
        if len(frames)!=1 or not int(frames[0],16)&1:return
        live.append(dict(batch=b,slot=slot,shown=f,sid=sid,phase=phase,changed=delta,
            us=dict(present=pres/1000,queued=q/1000,retired=r/1000,checked=c/1000)))
    return dict(live=live,drops=int(end[1]),closing=int(end[2]),during_gpu=any(x['phase'] for x in live))

def check(text):
    return batches(text,stream=stream)

if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(result)
    sys.exit(int(not result['verified']))
