"""Separate incoming swap gaps from driver time in the scripted desktop phases."""
import re
from statistics import mean
from manet_var53c37z20a7_log import check as prior,primary,live_transcript
from manet_var53c37z20a8_log import metrics

def phase_times(main):
    phases={}
    seen=set()
    for row in re.findall(r'^manet-c30: desk37 p=(\d+) n=(\d+) k=\d+ px=\d+ cmp=(\d+) base=\d+ total=(\d+) dt=(\d+) gap=(\d+) ',main,re.M):
        phase,n,cmp_us,driver,dt,gap=map(int,row)
        if n in seen or not dt or gap>dt: continue
        seen.add(n)
        phases.setdefault(phase,[]).append((n,cmp_us,driver,dt,gap))
    output={}
    for phase,rows in phases.items():
        ids,cmp_us,driver,dt,gap=zip(*rows)
        contiguous=all(b==a+1 for a,b in zip(ids,ids[1:]))
        output[phase]=dict(samples=len(dt),contiguous=contiguous,
            rate=1e6/mean(dt) if contiguous else None,over18=sum(t>18000 for t in dt),
            mean_driver_ms=mean(driver)/1000,mean_gap_ms=mean(gap)/1000,
            mean_compare_ms=mean(cmp_us)/1000,peak_ms=max(dt)/1000)
    return output

def check(raw):
    result=prior(raw)
    main=primary(live_transcript(raw.decode('utf8','replace'))[0])
    stats=metrics(main)
    stats['phases']=phase_times(main)
    result['cadence_z20a9']=stats
    return result
