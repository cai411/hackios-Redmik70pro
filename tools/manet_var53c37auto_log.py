"""Validate synthetic queue input separately from physical Goodix contacts."""
from pathlib import Path
import re,sys,json
from manet_var53c37_log import check as previous,distribution

def check(s):
    r=previous(s)
    h=r['input']
    def rows(pattern):
        return list(dict.fromkeys(tuple(map(int,x)) for x in re.findall(pattern,s)))
    sent=rows(r'auto37 up=(\d+) ms=(\d+) count=(\d+)')
    steps=rows(r'probe37 phase=(\d+) frame=(\d+) hash=(\d+) at=(\d+)')
    armed=rows(r'auto37 armed=(\d+) reader=(\d+)')
    r['sent']=sent
    r['armed']=armed
    r['phases']={}
    for phase in range(1,8):
        group=sorted((f,c,t) for g,f,c,t in steps if g==phase)
        pairs=list(zip(group,group[1:]))
        r['phases'][phase]=dict(samples=len(group),changes=sum(a[1]!=b[1] for a,b in pairs),
            mean_frame_ms=distribution([(b[2]-a[2])/72000 for a,b in pairs if b[0]-a[0]==3 and b[2]>a[2]]))
    r['queue_verified']=bool(len(armed)==1 and [n for n,ms,c in sent]==[0,1,2] and
        all(c==26 for n,ms,c in sent) and h['goodix']==[(0,0,0,0)] and h.get('raw')==78 and
        all(a==b+c+d for a,b,c,d,*_ in h['batches']))
    r['hid_verified']=bool(r['queue_verified'] and armed[0][1]==1 and len(h['readers'])==1 and
        h['readers'][0][0]==1 and h['virtual_failures']==0 and not h['wake'] and len(h['ups'])==3 and
        all(v and n==sum(t[2] for t in h['ups'][:j+1])-1 for j,(n,v,*_) in enumerate(h['ups'])) and
        h['samples']==h['passed'])
    return r
if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
