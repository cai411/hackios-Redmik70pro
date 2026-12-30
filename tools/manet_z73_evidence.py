"""Decode the precise float samples recorded at the z73 panel entry."""
import re
import struct
import math

def floats(words):
    seq=[struct.unpack('>f',int(v,16).to_bytes(4,'big'))[0] for v in words.split(',')]
    return [x if math.isfinite(x) else None for x in seq]

def projection(text):
    counts=None
    records={}
    errors=[]
    for line in text.splitlines():
        if not line.startswith('manet-z73: '):continue
        kv=dict(re.findall(r'(\w+)=([0-9a-f,]+)',line))
        if 'seen' in kv:
            if counts is not None:errors.append('duplicate counters')
            counts={k:int(v) for k,v in kv.items() if v.isdecimal()}
        elif 'quad' in kv:
            n=int(kv['quad'])
            if n in records:errors.append('replayed quad')
            records[n]=dict(draw=int(kv['draw']),reason=int(kv['reason']),mode=int(kv['mode']),
                            transform=floats(kv['xf']),vertices={})
        elif 'xyw' in kv:
            n=int(kv['q'])
            j=int(kv['v'])
            if n not in records or j in records[n]['vertices']:
                errors.append('unmatched vertex')
                continue
            records[n]['vertices'][j]={k:floats(kv[k]) for k in ('xyw','raw','uv')}
    if not counts:errors.append('missing UV counters')
    elif len(records)!=min(counts['seen'],12):errors.append('incomplete quad log')
    for r in records.values():
        vertices=r['vertices']
        if sorted(vertices)!=[0,1,2,3]:
            errors.append('incomplete corners')
            continue
        if r['reason']:continue
        corners={(int(a['xyw'][0]>=414),int(a['xyw'][1]>=896)):a for a in vertices.values()}
        if len(corners)!=4:
            errors.append('corner assignment')
            continue
        result=[]
        for k,(size,end) in enumerate([(828,(1,0)),(1792,(0,1))]):
            a,b=corners[0,0],corners[end]
            x,y=a['xyw'][k],b['xyw'][k]
            s,t=a['uv'][k],b['uv'][k]
            step=(t-s)*size/(y-x)
            start=s*size+(0.5-x)*step
            remap=[math.floor(start+i*step) for i in range(size)]
            if min(remap)<0 or max(remap)>=size:errors.append('unsafe range')
            result.append(dict(origin=x,limit=y,uv=[s,t],start=start,step=step,
                               changed=sum(i!=j for i,j in enumerate(remap))))
        r['axis']=result
    return dict(counters=counts,quads=records,errors=errors)
