"""Compare scheduler groups and separate raw events, wake-only, merged and HID calls."""
import re,json,sys
from pathlib import Path
from manet_var53c36_log import check as hid,gpu,distribution

def check(s):
    def rows(p):
        return list(dict.fromkeys(tuple(map(int,x)) for x in re.findall(p,s)))
    h=hid(s)
    h['legacy_complete']=h.pop('delivered')
    batches=rows(r'hid37 raw=(\d+) merged=(\d+) wake=(\d+) passed=(\d+) max=(\d+) late=(\d+) sum=(\d+) peak=(\d+)')
    h.update(batches=batches,balanced=False)
    if batches:
        raw,m,w,p,n,late,total,peak=max(batches)
        if raw and 1<=n<=16 and peak<=total<=raw*peak and late<=raw:
            h.update(raw=raw,merged=m,wake=w,passed=p,largest_batch=n,raw_late=late,
                     raw_mean_ms=total/raw/24000,raw_peak_ms=peak/24000)
            h['balanced']=bool(len(h['goodix'])==1 and raw==sum(h['goodix'][0][:3]) and
                all(a==b+c+d for a,b,c,d,*_ in batches))
    cpu=rows(r'cpu37 n=(\d+) frame=(\d+) workers=(\d+) moves=(\d+) changed=(\d+) base=(\d+) total=(\d+) interval=(\d+)')
    groups={}
    for n,f,w,m,change,base,total,delta in cpu:
        if n>=192 or not 1<=w<=8 or base>total+2 or change>1 or (n//8%2==0 and w!=1):
            raise ValueError('inconsistent scheduler record')
        groups.setdefault(w,[]).append((base,total,delta,change))
    stats={w:{k:distribution([x[j]/1000 for x in g if x[j]]) for j,k in enumerate(('base','total','interval'))} for w,g in groups.items()}
    return dict(input=h,workers_ms=stats,cpu_rows=cpu,gpu=gpu(s))

if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
