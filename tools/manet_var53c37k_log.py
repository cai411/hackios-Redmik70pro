"""Separate base draw times from swap intervals and sampled layer changes."""
from pathlib import Path
import re,sys,json
from manet_var53c37j_log import check as base
from manet_var53c35_log import distribution

def desktop(s):
    seen={}
    for r in re.findall(r'desk37 p=(\d+) n=(\d+) k=(\d+) px=(\d+) cmp=(\d+) base=(\d+) total=(\d+) dt=(\d+)',s):
        p,n,k,px,c,b,t,dt=map(int,r)
        if not (1<=p<=7 and 0<=k<=1 and 0<=px<=4608000*k and px%80==0 and c<=b+1 and b<=t+1):
            raise ValueError('invalid draw counters')
        if n in seen and seen[n]!=r:raise ValueError('frame conflict')
        seen[n]=r
    frames=[tuple(map(int,seen[n])) for n in sorted(seen)]
    probes=sorted(set(tuple(map(int,x)) for x in re.findall(r'probe37 phase=(\d+) frame=(\d+) hash=(\d+) at=(\d+)',s)))
    def stats(rows):
        late=[r for r in rows if r[7]>50000]
        return dict(n=len(rows),outside_draw_ms=distribution([max(0,r[7]-r[6])/1000 for r in late]),
                    low_draw_long=sum(r[6]<10000 for r in late),long33=sum(r[7]>33333 for r in rows),long50=sum(r[7]>50000 for r in rows),
                    **{name:distribution([r[i]/1000 for r in rows]) for i,name in [(4,'compare'),(5,'base'),(6,'total'),(7,'interval')]})
    stages={int(n):tuple(map(int,(gap,hold,q,prep))) for n,gap,hold,q,prep in re.findall(
        r'desk37 p=\d+ n=(\d+) k=\d+ px=\d+ cmp=\d+ base=\d+ total=\d+ dt=\d+ gap=(\d+) hold=(\d+) q=(\d+) prep=(\d+)',s)}
    out={}
    for label,phases in [('all',range(1,8)),('gesture',[2,4,6]),('later',[4,5,6,7]),('horizontal',[4,6])]:
        group=[r for r in frames if r[0] in phases]
        active=[r for r in group if r[2]]
        pairs=[(a,b) for a,b in zip(probes,probes[1:]) if a[0]==b[0] and a[0] in phases and b[1]-a[1]==3 and b[3]>a[3]]
        out[label]=dict(swaps=stats(group),unchanged=stats([r for r in active if not r[3]]),
            redraw=stats([r for r in active if r[3]]),fallback=stats([r for r in group if not r[2]]),
            avoided_pct=round(100*(1-sum(r[3] for r in active)/(4608000*len(active))),2) if active else None,
            samples=distribution([(b[3]-a[3])/72000 for a,b in pairs]),
            changes=distribution([(b[3]-a[3])/72000 for a,b in pairs if a[2]!=b[2]]))
        long=[row for row in group if row[7]>50000 and row[1] in stages]
        out[label]['stages']=dict(n=sum(row[1] in stages for row in group),long=len(long),
             gap_majority=sum(2*stages[row[1]][0]>row[7] for row in long),
             **{k:distribution([stages[row[1]][i]/1000 for row in long]) for i,k in enumerate(['gap','hold','queue','prep'])})
    out['missing']=frames[-1][1]-frames[0][1]+1-len(frames) if frames else None
    return out

def check(s):
    r=base(s)
    r['desktop']=desktop(s)
    return r
if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
