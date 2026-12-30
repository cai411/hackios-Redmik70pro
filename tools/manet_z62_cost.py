"""Cross-check CPU times and queues against the original device uptime."""
import re
from statistics import median

def blend_counts(text):
    pattern=(r'^manet-z63: rows=(\d+) fixed=(\d+) audits=(\d+) '
             r'bad=(\d+) pixels=(\d+)\r?$')
    lines=re.findall(pattern,text,re.M)
    if len(lines)!=1:return {'error':'missing or duplicate blend records'}
    rows,fixed,audits,bad,pixels=map(int,lines[0])
    short=rows-fixed
    if bad or short<0 or (rows and audits<32) or not (
            fixed*256+short*32<=pixels<=fixed*256+short*255):
        return {'error':'blend mismatch or invalid counters'}
    return dict(rows=rows,exact256=fixed,audits=audits,pixels=pixels)

def filter_counts(text):
    pattern=(r'^manet-z62: isolated=(\d+) audit=(\d+) bad=(\d+) aligned=(\d+) '
             r'horizontal=(\d+) vertical=(\d+) both=(\d+) pixels=(\d+)\r?$')
    rows=re.findall(pattern,text,re.M)
    if len(rows)!=1:return {'error':'missing or duplicate sampler summary'}
    isolated,checks,bad,a,x,y,xy,pixels=map(int,rows[0])
    total=a+x+y+xy
    if bad or isolated>1 or not 32*total<=pixels<=828*total or (total and checks<32):
        return {'error':'sampler mismatch or invalid counters'}
    return dict(isolated=isolated,checks=checks,rows=total,pixels=pixels,
                aligned=a,horizontal=x,vertical=y,both=xy)

def thread_cost(text, pacing, phase):
    # CPU reads bracket sendEvent inside the wall-time pair. A small
    # tolerance permits independent clock rounding. No extrapolation for
    # short calls, nested events or missing CPU clocks.
    if not phase or not pacing.get('held',{}).get('complete'):
        return {'error':'incomplete touch coverage'}
    a,b=phase['held']['start_us'],phase['held']['stop_us']
    sampled=re.findall(r'^manet-z62: event=(\d+) cpu=(\d+)\r?$',text,re.M)
    cpu={int(i):int(v) for i,v in sampled}
    events=[r for r in pacing['retained'] if r['end']-r['start']>=1000]
    if len(cpu)!=len(sampled) or set(cpu)!={r['event'] for r in events}:
        return {'error':'missing or duplicate CPU records'}
    results=[]
    for r in events:
        if not a<=r['start']<b:continue
        wall=r['end']-r['start']
        t=cpu[r['event']]
        if t>wall+2:return {'error':'CPU time unavailable or inconsistent'}
        results.append(dict(event=r['event'],offset=r['start']-a,wall_us=wall,
                            cpu_us=t,other_us=max(0,wall-t)))
    return dict(events=sorted(results,key=lambda r:-r['wall_us']))

def drag(text, data):
    timing=data['timing']
    p=timing.get('phases',{}).get(8)
    if not p or not p.get('held') or not timing.get('rows'):
        return {'error':'no verified drag'}
    a,b=p['held']['start_us'],p['held']['stop_us']
    rows=[r for r in timing['rows'] if a<=r['end']<b and r['fence']]
    if len(rows)!=p['held']['updates'] or not rows:return {'error':'update count'}
    start=rows[0]['begin']
    pattern=(r'manet-c30: submitR id=(\d+) tid=(\d+) same=(\d+) at=(\d+) '
             r'gap=(\d+) runnable=(\d+) cpu=(\d+) off=(\d+) ready=(\d+) run=(\d+) pri=(\d+)')
    submit=[]
    for match in re.findall(pattern,text):
        f,tid,same,at,gap,readytime,cpu,off,ready,run,pri=map(int,match)
        if f!=rows[0]['frame'] or abs(at-start)>1 or same!=1:continue
        if off<=ready<=run<=at and cpu<=readytime<=gap:
            submit.append(dict(tid=tid,gap_us=gap,cpu_us=cpu,
                first_wait_us=max(0,ready-max(off,a)),runnable_to_run_us=run-ready))
    result=dict(first=rows[0]['frame'],to_begin_us=start-a,
                render_median_us=median(r['render'] for r in rows),
                within_budget=sum(r['render']*60<=1000000 for r in rows),
                submit=submit[0] if len(submit)==1 else None)
    trace=data['timeline55']
    if not trace['errors']:
        jobs=[j for j in trace['jobs'] if a<=j['start']<b]
        result.update(jobs=len(jobs),max_queue_us=max((j['wait'] for j in jobs),default=None),
                      max_call_us=max((j['us'] for j in jobs),default=None))
    return result
