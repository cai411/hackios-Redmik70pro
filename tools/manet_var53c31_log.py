"""Separate fresh GPU submissions from exact-source display cache hits."""
import json,re,sys
from pathlib import Path
from manet_var53c30_log import HEADER,wide,distribution,prior

def rows31(part):
    draws=re.findall(r'manet-c30: draw=(\d+) sid=(\d+) rows=(\d+)\b',part)
    records=wide(re.sub(r'manet-c30: draw=[^\r\n]+','',part))
    if not records or len(draws)!=part.count('manet-c30: draw='):return
    fresh={v['frame']:v for v in records[1:]}
    times=re.findall(r'manet-gpu: c31 fresh=(\d+) capture=(\d+) queue=(\d+)',part)
    if [int(t[0]) for t in times]!=list(fresh):return
    for f,c,q in times:
        v=fresh[int(f)]
        v.update(capture_ms=int(c)/1e6,queue_ms=int(q)/1e6)
        if abs(sum(v[k+'_ms'] for k in ('capture','queue','stage','gpu','check'))-v['age_ms'])>0.000001:return
    hits={}
    counts={}
    for row in re.findall(r'manet-gpu: c31 hit=(\d+) sid=(\d+) group=(\d+) original=(\d+) valid=(\d+) ns=(\d+)',part):
        f,sid,g,original,valid,ns=map(int,row)
        if not sid or not ns or f in hits or f in fresh or original not in fresh or f<=original:return
        parent=fresh[original]
        if g!=parent['group'] or not valid or valid!=parent['valid']:return
        counts[original]=counts.get(original,0)+1
        if counts[original]>3:return
        hits[f]=dict(frame=f,sid=sid,group=g,original=original,valid=valid,age_ms=ns/1e6,used=0)
    if len(times)+len(hits)!=part.count('manet-gpu: c31 '):return
    for frame,sid,n in draws:
        f=int(frame)
        v=fresh.get(f) or hits.get(f)
        if not v or int(sid)!=v['sid'] or v['used'] or not 0<int(n)<=v['valid']:return
        marker=f'manet-c30: draw={frame} sid={sid} rows={n}'
        if not re.search(fr'manet-frame: shown={frame} layers=1 graphics=1 base={sid} at=\d+',part.split(marker,1)[1]):return
        v['used']=int(n)
    return records[0],list(fresh.values()),list(hits.values())

def check(text):
    prefix='manet-gpu: '+HEADER
    for part in reversed(text.replace(r'\n','\n').split(prefix)[1:]):
        result=rows31(part)
        if not result:continue
        probe,fresh,hits=result
        r=prior(prefix+re.sub(r'manet-gpu: c3[01] [^\r\n]+','',part))
        if not r['verified'] or r['frame_ids'][-1]>=fresh[0]['frame']:continue
        r.update(probe30=probe,fresh=fresh,hits=hits)
        for key,vs in [('fresh',fresh),('hit',hits),('all',fresh+hits)]:
            r[key+'_summary']=dict(frames=len(vs),displayed=sum(bool(v['used']) for v in vs),
                used=sum(v['used'] for v in vs),valid=sum(v['valid'] for v in vs),
                age_ms=distribution([v['age_ms'] for v in vs]))
        r['timings_ms']={k:distribution([v[k+'_ms'] for v in fresh]) for k in ('capture','queue','stage','gpu','check')}
        r['verified']=bool(r['all_summary']['used'])
        return r
    return {'verified':False,'desktop_composition':False}
if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(json.dumps(result,indent=2))
    sys.exit(int(not result['verified']))
