"""Use all complete frames from the three pinned z15b runs, z16d-a and z16e."""
import argparse
import hashlib
import json

from manet_z16d_compare import load, summarize, BASE, DIST, baseline, improved
from manet_var53c37z16e_log import D_HASH, timing, require
from manet_var53c37z16_log import cadence, frames


def load_e(suffix):
    stem='var53c37z16e-auto-startup-ram2c'
    path=DIST/f'xnu-{stem}-container-t291{suffix}.log'
    report_path=DIST/(stem+('-'+suffix if suffix else '')+'.json')
    report=json.loads(report_path.read_bytes())
    data=path.read_bytes()
    sha=hashlib.sha256(data).hexdigest()
    require(sha==report['log_sha256'],'z16e log mismatch')
    text=data.decode('utf8','replace')
    f=frames(text)
    trace=timing.analyze(text)
    rows=trace['rows']
    require(rows==report['waits_z16e']['rows'] and cadence(f.values())==report['display_cadence'],
            'z16e report mismatch')
    require(set(r['phase'] for r in rows)==set(range(2,10)), 'missing gesture phase')
    errors=[]
    for r in rows:
        i=r['frame']
        require(i-1 in f and not r.get('incomplete') and r['dt']>0, 'missing previous swap')
        errors.append(abs(f[i]['done']-f[i-1]['done']-r['dt']))
    require(max(errors)<=1,'inconsistent frame timestamps')
    return rows,dict(path=path.name,sha256=sha,intervals=len(rows),max_error_us=max(errors))


def compare(suffixes):
    runs,logs,ref,combined={},{},[],[]
    for suffix,h in zip(('','a','b'),BASE):
        name='z15b'+('-'+suffix if suffix else '')
        rows,logs[name]=load('z15b',suffix,h)
        runs[name]=summarize(rows)
        ref.extend(rows)
    runs['z15b_combined']=summarize(ref)
    for k,r in baseline().items():
        for field in ('n','elapsed_us','fps','dt_us','slow','slow_fraction','over_100ms'):
            require(runs['z15b_combined'][k][field]==r[field], 'baseline drift')
    rows,logs['z16d']=load('z16d','a',D_HASH)
    runs['z16d']=summarize(rows)
    require(suffixes and len(set(suffixes))==len(suffixes),'invalid run set')
    for suffix in suffixes:
        name='z16e'+('-'+suffix if suffix else '')
        rows,logs[name]=load_e(suffix)
        require(logs[name]['sha256'] not in [v['sha256'] for k,v in logs.items() if k!=name],
                'repeated capture')
        runs[name]=summarize(rows)
        combined.extend(rows)
    if len(suffixes)>1:
        runs['z16e_combined']=summarize(combined)
    diff={}
    for name,m in runs.items():
        if not name.startswith('z16e'):
            continue
        diff[name]={}
        for tag in ('z15b_combined','z16d'):
            d=diff[name][tag]={'joint_gain':improved(m,runs[tag])}
            for k,a in m.items():
                b=runs[tag][k]
                d[k]=dict(fps_pct=round(100*(a['n']*b['elapsed_us']/(b['n']*a['elapsed_us'])-1),3),
                          p95_delta_us=a['dt_us']['p95']-b['dt_us']['p95'],
                          slow_delta_pp=round(100*(a['slow_fraction']-b['slow_fraction']),3))
    return dict(method='Primary display completion intervals including repeated refreshes. Pooled by '
                'frame and time. Nearest-rank P95. Slow >50ms. Selected content only counts deltas '
                'over a retained snapshot. CPU and blocked statistics require consecutive same-thread End records.',
                logs=logs,runs=runs,deltas=diff)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suffix',action='append',choices=['first','a','b','c'])
    suffixes=[v if v!='first' else '' for v in parser.parse_args().suffix or ['first']]
    result=compare(suffixes)
    dest=DIST/('z16e'+''.join('-'+s for s in suffixes if s)+('-pooled' if len(suffixes)>1 else '')+'-comparison.json')
    with dest.open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
    for tag,g in result['runs'].items():
        if tag.startswith('z15b') and tag!='z15b_combined':continue
        for k in ('gestures','down','down_drag','down_release','phase2','phase3'):
            a=g[k]
            print(tag,k,a['n'],a['fps'],a['dt_us']['p95'],a['slow'],round(100*a['slow_fraction'],2),a['changed_per_second'])
    print(dest)
