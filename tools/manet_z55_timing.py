"""Join host-side CA23 calls to measured touch windows. No causal inference."""
import re

def correlate(text,client,timing):
    fields='job g w h prep queue start us'.split()
    pattern='manet-z55: '+' '.join(k+r'=(\d+)' for k in fields)
    jobs=[dict(zip(fields,map(int,m))) for m in re.findall(pattern,text)]
    errors=[]
    if len(jobs)!=client['sent'] or len(jobs)!=text.count('manet-z55: job='):
        errors.append('missing timestamps')
    if max((j['us'] for j in jobs),default=0)!=client['worst']:
        errors.append('peak duration')
    prev=0
    for n,j in enumerate(jobs,1):
        start=j['start']
        queued=j['queue'] or start
        if j['job']!=n or not prev<=j['prep']<=queued<=start or j['g'] not in (1,2):
            errors.append('order')
        j.update(end=start+j['us'],wait=start-queued,prepare_us=queued-j['prep'])
        prev=j['end']
    result=dict(errors=errors,jobs=jobs,phases={})
    if errors:return result
    for p,phase in timing.get('phases',{}).items():
        if not phase.get('held') or not phase.get('next_update_us'):continue
        a=phase['held']['start_us']
        b=a+phase['next_update_us']
        def overlap(x,y):return max(0,min(y,b)-max(x,a))
        first=dict(first_us=b-a,ioctl_us=0,queue_us=0,prepare_us=0,jobs=[])
        for j in jobs:
            if overlap(j['prep'],j['end']):
                first['jobs'].append(j['job'])
                q=j['queue'] or j['start']
                first['ioctl_us']+=overlap(j['start'],j['end'])
                first['queue_us']+=overlap(q,j['start'])
                first['prepare_us']+=overlap(j['prep'],q)
        result['phases'][str(p)]=first
    return result
