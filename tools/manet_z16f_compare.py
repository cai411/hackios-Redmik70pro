"""Compare complete runs with fixed z15b, z16d-a and both z16e logs.
No slicing of slow intervals, CPU counters are conditional, not full frame costs.
"""
import argparse
from hashlib import sha256
import json
from manet_z16d_compare import load, summarize, BASE, DIST, baseline, improved
from manet_z16e_compare import load_e
from manet_var53c37z16e_log import D_HASH, timing, require
from manet_var53c37z16f_log import E_HASH, reference_e
from manet_var53c37z16_log import cadence, frames


def load_f(suffix):
    name='var53c37z16f-auto-startup-ram2c'
    path=DIST/f'xnu-{name}-container-t291{suffix}.log'
    report=json.loads((DIST/(name+('-'+suffix if suffix else '')+'.json')).read_bytes())
    raw=path.read_bytes()
    h=sha256(raw).hexdigest()
    require(h==report['log_sha256'],'log mismatch')
    text=raw.decode('utf8','replace')
    f=frames(text)
    rows=timing.analyze(text)['rows']
    require(rows==report['waits_z16e']['rows'] and cadence(f.values())==report['display_cadence'],
            'cadence or timeline mismatch')
    require({r['phase'] for r in rows}==set(range(2,10)),'incomplete gestures')
    err=[]
    for r in rows:
        i=r['frame']
        require(i-1 in f and not r.get('incomplete') and r['dt']>0,'missing interval')
        err.append(abs(f[i]['done']-f[i-1]['done']-r['dt']))
    require(max(err)<=1,'interval mismatch')
    return rows,dict(path=path.name,sha256=h,intervals=len(rows),max_error_us=max(err),
                     functional=report['functional_z16f'],verified=report['verified_z16f'])


def compare(suffixes):
    require(suffixes in ([''],['','a']),'use the first complete capture and the same-image repeat in order')
    runs,logs,ref,old,all_new={},{},[],[],[]
    for s,h in zip(('','a','b'),BASE):
        name='z15b'+('-'+s if s else '')
        rows,logs[name]=load('z15b',s,h)
        runs[name]=summarize(rows)
        ref.extend(rows)
    runs['z15b_combined']=summarize(ref)
    rows,logs['z16d']=load('z16d','a',D_HASH)
    runs['z16d']=summarize(rows)
    for s,h in zip(('','a'),E_HASH):
        name='z16e'+('-'+s if s else '')
        rows,logs[name]=load_e(s)
        require(logs[name]['sha256']==h,'wrong z16e control')
        old.extend(rows)
        runs[name]=summarize(rows)
    runs['z16e_combined']=summarize(old)
    for tag,control in [('z15b_combined',baseline()),('z16e_combined',reference_e())]:
        for k,r in control.items():
            for field in ('n','elapsed_us','fps','dt_us','slow','slow_fraction','over_100ms'):
                require(runs[tag][k][field]==r[field],'baseline drift '+tag)
    for s in suffixes:
        name='z16f'+('-'+s if s else '')
        rows,logs[name]=load_f(s)
        runs[name]=summarize(rows)
        all_new.extend(rows)
    require(len({v['sha256'] for v in logs.values()})==len(logs),'duplicate capture')
    if len(suffixes)==2:runs['z16f_combined']=summarize(all_new)
    diff={}
    for name,cur in runs.items():
        if not name.startswith('z16f'):continue
        diff[name]={}
        for tag in ('z15b_combined','z16d','z16e_combined'):
            ref=runs[tag]
            d=diff[name][tag]={'joint_gain':improved(cur,ref)}
            for k,a in cur.items():
                b=ref[k]
                d[k]=dict(fps_pct=round(100*(a['n']*b['elapsed_us']/(b['n']*a['elapsed_us'])-1),3),
                          p95_delta_us=a['dt_us']['p95']-b['dt_us']['p95'],
                          slow_delta_pp=round(100*(a['slow_fraction']-b['slow_fraction']),3))
                if b['changed_per_second'] is not None and a['changed_per_second'] is not None:
                    d[k]['changed_fps_delta']=round(a['changed_per_second']-b['changed_per_second'],3)
    combined=diff.get('z16f_combined',{})
    strict=bool(combined and all(d['joint_gain'] for d in combined.values()))
    repeatable=bool(strict and all(d['joint_gain'] for a in diff.values() for d in a.values()))
    functional=len(suffixes)==2 and all(v['functional'] for k,v in logs.items() if k.startswith('z16f'))
    changed=bool(combined and all(combined[t][p].get('changed_fps_delta',0)>0
                              for t in ('z16d','z16e_combined') for p in ('gestures','down')))
    return dict(method='All primary desk37 completion intervals. FPS = count / total seconds. '
                'Nearest-rank P95. Slow > 50000us. Phase 8 drag, phases 8+9 down, 2..9 overall. '
                'Changed counts only comparable atlas samples, not unique whole-screen frames.',
                logs=logs,runs=runs,differences=diff,pooled_performance=strict,
                both_runs_performance=repeatable,both_runs_functional=functional,
                pooled_changed_improved=changed,verified=bool(repeatable and functional and changed))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--first-only',action='store_true')
    args=cli.parse_args()
    result=compare([''] if args.first_only else ['','a'])
    path=DIST/('z16f-comparison.json' if args.first_only else 'z16f-a-pooled-comparison.json')
    with path.open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2);f.write('\n')
    for k in ('gestures','down','down_drag','down_release','phase2'):
        print(k,'runs, frames, fps, p95(us), slow(%), changed/s, swap p50(us)')
        for name,m in result['runs'].items():
            if name in ('z15b_combined','z16d','z16e_combined') or name.startswith('z16f'):
                a=m[k]
                print(name,a['n'],a['fps'],a['dt_us']['p95'],round(100*a['slow_fraction'],3),
                      a['changed_per_second'],a['swap_us']['p50'])
    print({k:v for k,v in result.items() if isinstance(v,bool)})
