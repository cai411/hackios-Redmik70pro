"""Measure the scripted presenter separately from the queue 3 offscreen proof."""
from manet_var53c37z20a9_log import check as prior,primary,live_transcript
import re
from statistics import mean
from math import ceil

def presentation(main):
    events={}
    for name,line in re.findall(r'^manet-c30: (desk37|showV) (.*)$',main,re.M):
        d={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)}
        key=d['f'] if name=='showV' else d['n']
        events.setdefault(key,{})[name]=d
    motion=[];shown=[]
    for n,event in sorted(events.items()):
        d=event.get('desk37',{})
        if 6<=d.get('p',0)<=9 and d.get('dt'):
            motion.append(d)
            if 'showV' in event:shown.append(event['showV'])
    if not motion:return {'samples':0}
    dt=sorted(d['dt'] for d in motion)
    consecutive=all(b['n']==a['n']+1 for a,b in zip(motion,motion[1:]))
    return dict(samples=len(dt),contiguous=consecutive,
        swap_hz=1e6/mean(dt) if consecutive else None,
        p95_ms=dt[ceil(len(dt)*.95)-1]/1000,peak_ms=max(dt)/1000,
        over33=sum(t>33333 for t in dt),over50=sum(t>50000 for t in dt),
        driver_ms=mean(d['total'] for d in motion)/1000,
        gap_ms=mean(d['gap'] for d in motion)/1000,
        gpu_requests=len(shown),
        sampled_ok=sum(s['used']==s['n'] and s['read']==16 and not s['bad'] for s in shown),
        gpu_wait_ms=mean(s['waitX'] for s in shown)/1000 if shown else None,
        zero_pixels=sum(d['px']==0 for d in motion),
        skipped_all_phases=len(re.findall(r'^manet-z29: duplicate=',main,re.M)))

def check(raw):
    result=prior(raw)
    result['presentation_z20c']=presentation(primary(live_transcript(raw.decode('utf8','replace'))[0]))
    return result

if __name__=='__main__':
    from pathlib import Path
    import sys
    for path in sys.argv[1:]:
        print(path,check(Path(path).read_bytes())['presentation_z20c'])
