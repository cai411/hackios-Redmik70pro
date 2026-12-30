"""Reconcile confirmed write gaps with touch timestamps. No panel FPS inference."""
from pathlib import Path
from statistics import median
import json,sys
from manet_z23_layers import record

def bands(lines,texture,selection):
    a=record(lines,'manet-z96: ','shifted gained outside phase hit0 uses0 px0 hit1 uses1 px1')
    if (a['outside']+a['phase']!=selection['grid'] or
        a['uses0']+a['uses1']!=texture['uses'] or a['px0']+a['px1']!=texture['px'] or
        not a['shifted']<=texture['submitted']<=2 or
        not a['shifted']<=a['gained']<=255*a['shifted']):
        raise ValueError('bad vertical counters')
    for i in '01':
        if (a['uses'+i]>a['hit'+i] or
           not 96*a['uses'+i]<=a['px'+i]<=828*a['uses'+i]):
            raise ValueError('bad vertical slot '+i)
    return a

def gaps(times):
    dt=[b-a for a,b in zip(times,times[1:])]
    if any(x<0 for x in dt):raise ValueError('time reversed')
    return dict(n=len(dt),median=median(dt) if dt else None,peak=max(dt,default=None),
                over33=sum(x*60>2000000 for x in dt),over50=sum(x>50000 for x in dt),
                intervals=dt)

def pacing(data,p):
    if data['errors'] or not data['touch']['timing_verified']:raise ValueError('unverified input')
    t=data['timing'];h=t['phases'][p]['held'];start=h['start_us'];end=h['stop_us']
    writes=[r for r in t['rows'] if r['fence'] and start<=r['end']<end]
    if len(writes)!=h['updates'] or gaps([start]+[r['end'] for r in writes]+[end])['peak']!=h['peak_gap_us']:
        raise ValueError('missing receipt')
    if p=='8':writes=[r for r in writes if r['begin']>=start+data['pan80']['end']]
    big=[r for r in writes if r['pixels']>=1000000]
    results={}
    for name,subset in [('all',writes),('large',big)]:
        times=[r['end']-start for r in subset]
        results[name]=dict(first=times[0] if times else None,**gaps(times))
    return results

if __name__=='__main__':
    versions=sys.argv[1:] or ['z92','z93','z94','z95','z96']
    dist=Path(__file__).resolve().parents[1]/'dist'
    a=json.loads((dist/(versions[-1]+'-comparison.json')).read_text(encoding='utf8'))
    for v in versions:
        d=a[v]
        if v=='z96':
            raw=dist/'xnu-var53c37z96-auto-startup-ram2c-container-t236.log'
            from manet_z20e_compare import primary,live_transcript,separate_d31
            lines=separate_d31(primary(live_transcript(raw.read_text(encoding='utf8',errors='replace'))[0])).splitlines()
            print(v,'bands',json.dumps(bands(lines,d['samplers78']['8']['texture'],d['focus95']['selection'])))
        for p in '468':print(v,p,json.dumps(pacing(d,p)))
