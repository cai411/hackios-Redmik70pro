"""Compare all primary gesture intervals with the original z15b and z16c runs."""
from collections import Counter
from hashlib import sha256
import argparse
import json
from manet_var53c37z16_log import DIST, BASE, GROUPS, frames, cadence, baseline, stats, improved
from manet_z16d_waits import analyze

C_HASH = '389348b4c829445c39abcb4f64c04004f5a05586ee3baaee169e08add4cae6b7'


def load(tag, suffix='', pin=None):
    stem = 'var53c37'+tag+'-auto-startup-ram2c'
    path = DIST/f'xnu-{stem}-container-t291{suffix}.log'
    data = path.read_bytes()
    report = None
    if tag != 'z15b':
        report_path = stem + ('-'+suffix if suffix else '') + '.json'
        report = json.loads((DIST/report_path).read_bytes())
        if not pin:
            pin = report['log_sha256']
        if pin != report['log_sha256']:
            raise ValueError(report_path)
    if sha256(data).hexdigest() != pin:
        raise ValueError(path.name)
    text = data.decode('utf8','replace')
    f = frames(text)
    rows = analyze(text)['rows']
    if {r['phase'] for r in rows} != set(range(2,10)):
        raise ValueError('incomplete gestures')
    errors = []
    for r in rows:
        i = r['frame']
        if i-1 not in f or r.get('incomplete') or r['dt'] <= 0:
            raise ValueError(f'incomplete timestamps {tag} {i}')
        errors.append(abs(f[i]['done']-f[i-1]['done']-r['dt']))
    if max(errors)>1:
        raise ValueError('display interval mismatch')
    if report and cadence(f.values()) != report['display_cadence']:
        raise ValueError('report mismatch')
    return rows,dict(path=path.name,sha256=pin,intervals=len(rows),max_error_us=max(errors))


def metrics(rs):
    elapsed=sum(r['dt'] for r in rs)
    slow=[r for r in rs if r['dt']>50000]
    content=Counter(r['content'] for r in rs)
    return dict(n=len(rs),elapsed_us=elapsed,fps=round(1e6*len(rs)/elapsed,3),
                dt_us=stats(r['dt'] for r in rs),slow=len(slow),slow_fraction=len(slow)/len(rs),
                over_100ms=sum(r['dt']>100000 for r in rs),selected_content=content,
                changed_per_second=(round(content['changed']*1e6/elapsed,3) if not content['unknown'] else None),
                slow_totals_us={k:sum(r[k] for r in slow) for k in ('before','draw','after')},
                swap_us=stats(r['end']-r['begin'] for r in rs),
                end_cpu_us=stats(r['end_cpu'] for r in rs if 'end_cpu' in r),
                end_blocked_us=stats(r['end_blocked'] for r in rs if 'end_blocked' in r))


def summarize(rows):
    groups={**GROUPS,**{f'phase{p}':(p,) for p in range(2,10)}}
    return {k:metrics([r for r in rows if r['phase'] in phases]) for k,phases in groups.items()}


def compare(suffix):
    logs,runs,base={},{},[]
    for s,h in zip(('','a','b'),BASE):
        name='z15b'+('-'+s if s else '')
        rows,logs[name]=load('z15b',s,h)
        runs[name]=summarize(rows)
        base.extend(rows)
    runs['z15b_combined']=summarize(base)
    for k,a in baseline().items():
        for field in ('n','elapsed_us','fps','slow','slow_fraction','over_100ms','dt_us'):
            if runs['z15b_combined'][k][field]!=a[field]:
                raise ValueError(k+' '+field)
    for tag,s,h in [('z16c','',C_HASH),('z16d',suffix,None)]:
        rows,logs[tag]=load(tag,s,h)
        runs[tag]=summarize(rows)
    diff={}
    for tag in ('z15b_combined','z16c'):
        diff[tag]={'joint_gain':improved(runs['z16d'],runs[tag])}
        for k,a in runs['z16d'].items():
            b=runs[tag][k]
            diff[tag][k]=dict(fps_pct=round(100*((a['n']*b['elapsed_us'])/(b['n']*a['elapsed_us'])-1),3),
                              p95_delta_us=a['dt_us']['p95']-b['dt_us']['p95'],
                              slow_delta_pp=round(100*(a['slow_fraction']-b['slow_fraction']),3))
    return dict(method=('Completion cadence including repeat refreshes, nearest-rank P95, slow >50000 us. '
                        'z15b pools all three runs. Delta evidence is restricted to reused selected spans. '
                        'CPU and blocked distributions use only available precise same-thread End intervals. '
                        'Timing partitions use the portion of each interval falling before, during or after swap.'),
                logs=logs,runs=runs,z16d_minus_reference=diff)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suffix',default='',choices=['','a','b','c'])
    s=parser.parse_args().suffix
    result=compare(s)
    path=DIST/('z16d'+('-'+s if s else '')+'-comparison.json')
    with path.open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
    for name in ('z15b_combined','z16c','z16d'):
        for k in ('gestures','down','down_drag','down_release'):
            r=result['runs'][name][k]
            print(name,k,r['n'],r['fps'],r['dt_us'],r['slow'],round(r['slow_fraction']*100,2),r['selected_content'])
    print(path)
