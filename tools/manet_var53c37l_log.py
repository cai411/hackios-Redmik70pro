"""Observe long main-loop turns and the swap interval. Coverage is sampled."""
import re,json,sys
from pathlib import Path
from manet_var53c37k_log import check as base,distribution
def timing(s):
    turns={k:[] for k in ('bb','sb')}
    for k,n,w,p,d,l in set(re.findall(r'loop37 proc=(bb|sb) n=(\d+) wake=(\d+) pre=(\d+) done=(\d+) lost=(\d+)',s)):
        w,p,d,l=map(int,(w,p,d,l))
        if 0<w<=p<=d:turns[k].append((w,p,d,l))
    frames={}
    for v in re.findall(r'desk37 p=(\d+) n=(\d+) k=\d+ px=\d+ cmp=\d+ base=\d+ total=\d+ dt=(\d+) gap=(\d+) hold=\d+ q=\d+ prep=\d+ id=(\d+) begin=(\d+) end=(\d+) done=(\d+)',s):
        p,n,dt,gap,num,b,e,d=map(int,v)
        if not 0<=b<=e<=d or gap>dt+2:raise ValueError('inconsistent time')
        if n in frames and frames[n]!=v:raise ValueError('conflicting frame')
        frames[n]=v
    lifts={3+2*int(i):int(sec)*1000000+int(frac) for sec,frac,i in re.findall(
        r'\[\s*(\d+)\.(\d{6})\]: manet-c30: auto37 up=(\d+) ms=\d+ count=26',s)}
    out={}
    for label,phases in [('all',range(1,8)),('later',[4,5,6,7]),('horizontal',[4,6]),('swipe',[2,4,6]),('settle',[3,5,7]),('coast',[3,5,7]),('release1',[3])]:
        group=[tuple(map(int,x)) for x in frames.values() if int(x[0]) in phases]
        if label in ('settle','coast','release1'):
            lower=300000 if label=='coast' else 0
            group=[x for x in group if x[0] in lifts and lower<=x[7]-lifts[x[0]]<1300000]
        late=[x for x in group if x[2]>50000]
        matched=[x for x in late if x[5]]
        def dist(g):return distribution([x/1000 for x in g])
        r=dict(n=len(group),matched=sum(bool(x[5]) for x in group),late=len(late),late_matched=len(matched),
               interval=dist(x[2] for x in group),swap=dist(x[6]-x[5] for x in group if x[5]),
               long_swap=dist(x[6]-x[5] for x in matched),
               long_pre=dist(max(0,x[5]-x[7]+x[2]) for x in matched),
               long_post=dist(x[7]-x[6] for x in matched),
               swap_majority=sum(min(x[6]-x[5],x[3])*2>x[2] for x in matched))
        for proc,rows in turns.items():
            def overlap(t,x):return t[0]<x[7] and t[2]>x[7]-x[2]
            used=[t for t in rows if any(overlap(t,x) for x in group)]
            r[proc]=dict(n=len(used),work=dist(t[1]-t[0] for t in used),commit_window=dist(t[2]-t[1] for t in used),
                long_overlap=sum(any(overlap(t,x) and t[2]-t[0]>12000 for t in used) for x in late),
                lost=max((t[3] for t in used),default=None))
        out[label]=r
    return out
def check(s):
    r=base(s)
    r['ca']=timing(s)
    r['focus']=sorted(set((int(at),int(ui),int(big),int(all_mask)) for ui,big,all_mask,at in re.findall(
        r'focus37 ui=(\d+) big=(\d+) all=(\d+) at=(\d+)',s)))
    r['focus_three']=bool([x[1:] for x in r['focus']]==[(1,12,15),(0,12,15)]*3)
    r['focus_ms']=[(b[0]-a[0])/24000 for a,b in zip(r['focus'][::2],r['focus'][1::2]) if (a[1],b[1])==(1,0)]
    return r
if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
