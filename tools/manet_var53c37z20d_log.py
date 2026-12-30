"""Keep A2D desktop results distinct from the legacy patch and queue 3 test."""
import re
from statistics import mean
from math import ceil
from manet_var53c37z20a9_log import check as prior,primary,live_transcript

def desktop(main, compact=()):
    by_frame={}
    errors=[]
    last=0
    for line in re.findall(r'manet-c30: d30 f=\d+ .*? err=\d+',main,re.M):
        row={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)}
        if set(row)!=set("f s m l n e px c t g w b v d r bad h err".split()):
            errors.append("incomplete record")
            continue
        f=row['f']
        if f in by_frame or f<=last:
            errors.append(f"order {f}")
            continue
        by_frame[f]=row
        last=f
    samples=[]
    for text in re.findall(r'manet-c30: desk37 p=[2-9] .*? done=\d+',main,re.M):
        d={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',text)}
        if all(k in d for k in ('n','dt','gap','done','begin','end','total','p','px')) and d['dt']:
            samples.append(d)
    for row,swap in compact:
        if row['f'] in by_frame:
            errors.append('duplicate compact frame')
            continue
        by_frame[row['f']]=row
        if swap['dt'] and 2<=swap['p']<=9:samples.append(swap)
    samples.sort(key=lambda x:x['n'])
    if any(x['gap']>x['dt']+1 or not 0<x['begin']<=x['end']<=x['done'] for x in samples):
        errors.append('invalid swap timing')
    if any(a['p']>b['p'] for a,b in zip(samples,samples[1:])):
        errors.append('unordered phases')
    def valid(r):
        return (r['m']==1 and r['s'] and 1<=r['l']<=4 and 1<=r['n']<=900 and
            r['e']==0x3800+r['n'] and 0<r['px']<=4608000 and r['v']==143 and
            0<r['r']<=16 and not r['bad'] and not r['err'] and r['d']<=1+r['l'] and
            r['l']<=r['c']<=r['l']+1 and 0<r['g']<=r['w']+1)
    gpu=[by_frame[k] for k in sorted(by_frame) if valid(by_frame[k])]
    if any(b['n']<=a['n'] for a,b in zip(gpu,gpu[1:])):errors.append('nonmonotonic GPU fence')
    for d in samples:
        r=by_frame.get(d['n'])
        if r and r['m']==1 and r['px']!=d['px']:errors.append('pixel count')
    def interval(d):
        r=by_frame.get(d['n'])
        gpu=bool(r and valid(r))
        waited=min(d['gap'],max(0,d['begin']-d['done']+d['dt']))
        return dict(frame=d['n'],phase=d['p'],dt_us=d['dt'],before_begin_us=waited,
                    render_us=d['gap']-waited,after_submit_us=max(0,d['dt']-d['gap']),
                    driver_us=d['total'],gpu_us=r['g'] if gpu else None,
                    fence=r['e'] if gpu else None,pixels=r['px'] if gpu else None)
    def group(rows):
        if not rows:return {'samples':0}
        dt=sorted(x['dt'] for x in rows)
        adjacent=all(x['n']+1==y['n'] and abs(y['done']-x['done']-y['dt'])<=1
                     for x,y in zip(rows,rows[1:]))
        work=[by_frame[d['n']] for d in rows if d['n'] in by_frame]
        matched=[r for r in work if valid(r)]
        duplicates=sum(r['m']==2 and not r['err'] and not r['px'] for r in work)
        elapsed=sum(dt)
        late=[r for r in rows if r['dt']>50000]
        adjacent=adjacent and all(x['gap']<=x['dt']+1 for x in rows)
        # Clip submission work to the current interval. SwapBegin may run
        # before the last swap completed. Only the positive gap is exposed.
        idle=[min(r['gap'],max(0,r['begin']-(r['done']-r['dt']))) for r in rows]
        return dict(samples=len(dt),contiguous=adjacent,swap_hz=1e6/mean(dt) if adjacent else None,
            first=rows[0]['n'],last=rows[-1]['n'],elapsed_us=elapsed,
            confirmed_per_second=len(matched)*1e6/elapsed if matched and adjacent else None,
            over_budget=sum(t*60>1000000 for t in dt),over33=sum(t*30>1000000 for t in dt),
            over100=sum(t>100000 for t in dt),over50_gap=sum(r['gap']>50000 for r in late),
            late_gap_fraction=sum(r['gap'] for r in late)/sum(r['dt'] for r in late) if late else None,
            before_begin_ms=mean(idle)/1000,
            exposed_render_ms=(sum(r['gap'] for r in rows)-sum(idle))/len(rows)/1000,
            after_submit_ms=mean(max(0,r['dt']-r['gap']) for r in rows)/1000,
            p95_ms=dt[ceil(.95*len(dt))-1]/1000,peak_ms=max(dt)/1000,over50=sum(t>50000 for t in dt),
            driver_ms=mean(r['total'] for r in rows)/1000,gap_ms=mean(r['gap'] for r in rows)/1000,
            render_ms=mean(r['end']-r['begin'] for r in rows)/1000,
            gpu=len(matched),duplicate=duplicates,unconfirmed=len(dt)-len(matched)-duplicates,
            avg_ms={k:mean(r[k] for r in matched)/1000 for k in 'tgwb'} if matched else {},
            grid_changes=sum(a['h']!=b['h'] for a,b in zip(matched,matched[1:])))
    return dict(verified_gpu_swaps=len(gpu),whole=sum(r['px']==4608000 for r in gpu),
        multi=sum(r['l']>1 for r in gpu),sample_pairs=sum(r['r'] for r in gpu),
        bad=sum(r['bad'] for r in by_frame.values()),invalid=sum(r['m']==1 and not valid(r) for r in by_frame.values()),
        failures=[(r['f'],r['err'],r['d']) for r in by_frame.values() if r['err']],
        errors=errors,retained=group(samples),tail=group([r for r in samples if r['p']>=6]),
        longest=[interval(d) for d in sorted(samples,key=lambda d:-d['dt'])[:10]],
        phases={p:group([r for r in samples if r['p']==p]) for p in range(2,10)},panel_fps=None)

def check(raw):
    result=prior(raw)
    result['desktop_z20d']=desktop(primary(live_transcript(raw.decode('utf8','replace'))[0]))
    return result
