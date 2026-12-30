"""Measure warm offscreen completions separately from display-driver deliveries."""
import re
from manet_var53c37z20a7_log import check as prior, primary, live_transcript


def metrics(main):
    result={'panel_fps':None,'driver_windows':[]}
    bursts=re.findall(r'^manet-z28: offscreen=120 ns=(\d+) peak=(\d+) late=(\d+) wraps=2\r?$',main,re.M)
    if len(bursts)==1:
        total,peak,late=map(int,bursts[0])
        if 0<peak<=total<=120*peak and 0<=late<=120:
            result['offscreen']=dict(frames=120,mean_ms=total/120e6,peak_ms=peak/1e6,
                                     late=late,elapsed_ns=total)
    last=0
    for row in re.findall(r'^manet-c30: desktop28 n=(\d+) us=(\d+) late18=(\d+) driver=(\d+) gap=(\d+) dirty=(\d+) flips=(\d+)\r?$',main,re.M):
        frame,us,late,cost,gap,dirty,flips=map(int,row)
        if frame-last<120 or not us or max(late,dirty)>120:continue
        last=frame
        result['driver_windows'].append(dict(end=frame,rate=120e6/us,late18=late,
            mean_driver_ms=cost/120000,mean_gap_ms=gap/120000,dirty=dirty,flip_buffers=flips))
    return result


def check(raw):
    result=prior(raw)
    m=metrics(primary(live_transcript(raw.decode('utf8','replace'))[0]))
    result['cadence_z20a8']=m
    result['verified_z20a8']=bool(result['verified_z20a7'] and 'offscreen' in m)
    return result
