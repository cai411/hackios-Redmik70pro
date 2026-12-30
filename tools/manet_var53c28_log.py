"""Bounded c28 A2D probe, display wall times and c27 retirement checks."""
import json,re,sys
from pathlib import Path
from manet_var53c26_log import HEADER,distribution,check as service

def check(s,*,late_pair=False):
    prefix='manet-gpu: '+HEADER
    best={'verified':False,'desktop_composition':False}
    for piece in reversed(s.replace(r'\n','\n').split(prefix)[1:]):
        scale=re.findall(r'manet-gpu: c28 scale=2 nearest_bad=(\d+) linear_bad=(\d+) over_bad=(\d+) guard=(\d+) ns=(\d+)',piece)
        if len(scale)!=1:continue
        a,b,c,g,t=map(int,scale[0])
        info=dict(nearest_bad=a,linear_bad=b,over_bad=c,guard=g,elapsed_us=t/1000)
        times={}
        for row in re.findall(r'manet-c28: frame=(\d+) scaled=(\d) filter=(\d+) upper=(\d+) base_us=(\d+) over_us=(\d+) copy_us=(\d+) total_us=(\d+)',piece):
            f,*v=map(int,row)
            if f in times and times[f]!=v:break
            times[f]=v
        else:
            active=[v for v in times.values() if v[3]>0]
            r=service(prefix+piece,pattern=True,latest=True,late_pair=late_pair)
            r['service_verified']=r['verified']
            r['scale']=info
            r['base_frames']=len(active)
            r['base_share_pct']=distribution([100*v[3]/v[6] for v in active if v[6]])
            r['active_total_ms']=distribution([v[6]/1000 for v in active])
            if any(v[3]+v[4]+v[5]>v[6]+2 for v in active):continue
            r['scaled_frames']=sum(x[0] for x in active)
            r['filter_frames']=sum(bool(x[1]) for x in active)
            r['upper_frames']=sum(bool(x[2]) for x in times.values())
            r['cpu_ms']={name:distribution([v[i]/1000 for v in times.values() if v[i]]) for i,name in enumerate(('base','upper','copy','total'),3)}
            r['verified']=bool(r['service_verified'] and not (a or b or c or g) and t and active)
            if r['service_verified']:return r
            if len(active)>=best.get('base_frames',0):best=r
    return best
if __name__=='__main__':
    r=check(Path(sys.argv[1]).read_text(encoding='utf8',errors='replace'))
    print(json.dumps(r,indent=2))
    sys.exit(int(not r['verified']))
