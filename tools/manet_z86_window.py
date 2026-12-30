"""Reconcile first Control Center gesture with raw receipts and class timings.

All times are microseconds. Do not infer panel FPS or a visible change from
a completed write, or promote an unchecked capture to verified timing.
"""
import hashlib
import json
import re
import sys
from pathlib import Path
from statistics import median

from manet_cc_latency import summary, focus86, focus87, focus88, focus89, focus90, focus91
from manet_z20e_compare import primary, live_transcript, measure

DIST = Path(__file__).resolve().parents[1] / 'dist'


def check(ver, data):
    if not __debug__:
        raise RuntimeError('assertions required')
    result = summary(dict(data, source_version=ver), diagnostic=True)
    if not result['verified']:
        assert data.get('confirmed_only', {}).get('verified') is False
        diag = timing = data['confirmed_only']
    else:
        diag, timing = data, data['timing']
    raw = (DIST / f'xnu-var53c37{ver}-auto-startup-ram2c-container-t236.log').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == data['sha256']
    text = primary(live_transcript(raw.decode('utf8','replace'))[0])
    trace = []
    measure(text, trace=trace)
    if ver in ('z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        from manet_z20e_compare import separate_d31
        text = separate_d31(text)
    streams = data['gesture_evidence']['streams']
    assert streams and all(s['complete'] and s['corner_verified'] for s in streams)
    assert not data['checks78'] and not data['checks79']
    assert len(trace) == len(timing['rows'])
    if not result['verified']:
        assert [r['f'] for r,t in trace if r['m'] not in (1,2)] == [diag['unchecked']]
        assert trace[0][0]['f'] == diag['unchecked'] and trace[0][1]['p'] == 2
    a, b = (int(x) for x in re.findall(r'manet-z16d: hid p=[89] posted=(\d+)', text))
    held = timing['phases']['8']['held']
    assert (a,b) == (held['start_us'],held['stop_us'])
    assert trace[0][1]['done'] < a < b < trace[-1][1]['done']
    start = trace[0][0]['f']
    writes = []
    for i, ((r,t), row) in enumerate(zip(trace,timing['rows'])):
        assert r['f'] == t['n'] == row['frame'] == start+i
        assert (t['begin'],t['done'],r['e']) == (row['begin'],row['end'],row['fence'])
        assert not r['bad'] and not r['err']
        if i:
            assert t['done'] >= trace[i-1][1]['done']
        if not a <= t['done'] < b:
            continue
        if r['m'] == 2:
            assert not r['n'] and not r['e'] and not r['px']
            continue
        assert r['m'] == 1 and r['s'] and r['n'] and r['e'] == 0x3800+r['n']
        assert t['begin'] <= t['end'] <= t['done']
        if writes:
            assert row['fence'] == writes[-1]['fence']+1
        writes.append(row)
    assert len(writes) == held['updates']
    pan = diag['pan80']
    post = [r for r in writes if r['begin'] >= a+pan['end']]
    assert (post[0]['begin']-a,post[0]['end']-a) == (pan['next_begin'],pan['next_write'])
    gaps = [v['end']-u['end'] for u,v in zip(post,post[1:])]
    rows = diag.get('children85',{}).get('by_class',{})
    glass = [r for k,r in rows.get('layout_before_or_after',{}).items() if k.endswith('GlassGroupLayerView')]
    focus = diag.get('focus86')
    if ver in ('z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        assert focus == focus86(text.splitlines(),diag)
        assert focus['glass']['calls'] <= sum(row['count'] for row in glass)
        assert data['control79']['outside_drag']
    if ver in ('z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        assert diag['focus87'] == focus87(text.splitlines(),dict(diag,plane72=data['plane72']))
    if ver in ('z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        assert diag['focus88']==focus88(text.splitlines(),diag)
    if ver in ('z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        assert diag['focus89']==focus89(text.splitlines(),diag)
    if ver in ('z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        assert diag['focus90']==focus90(text.splitlines(),diag,coordinates=ver in ('z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'))
    if ver in ('z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        assert diag['focus91']==focus91(text.splitlines(),diag)
    if ver in ('z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        from manet_cc_latency import focus92
        assert diag['focus92']==focus92(text.splitlines(),diag)
    if ver in ('z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        from manet_cc_latency import focus93
        assert diag['focus93']==focus93(text.splitlines())
    if ver in ('z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        from manet_cc_latency import focus94
        assert diag['focus94']==focus94(text.splitlines())
    if ver in ('z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        from manet_cc_latency import focus95
        assert diag['focus95']==focus95(text.splitlines())
    if ver in ('z102','z103','z104','z105','z106','z107','z108','z109'):
        from manet_z102_trace import coverage,projection103
        assert diag['coverage102']==coverage(text.splitlines(),diag['focus90'])
        if ver in ('z103','z104','z105','z106','z107','z108','z109'):
            assert diag['projection103']==projection103(text.splitlines(),diag['coverage102'])
    return dict(z95=diag.get('focus95'),z94=diag.get('focus94'),z93=diag.get('focus93'),z92=diag.get('focus92'),z91=diag.get('focus91'),z90=diag.get('focus90'),z89=diag.get('focus89'),z88=diag.get('focus88'),verified=result['verified'], rates=[r['rate'] for r in result['phases'].values()],
                down=result['phases']['8'], pan=result['pan'], focus=focus, z87=diag.get('focus87'),
                before_down=data['control79']['before_down'], prep=data['control79']['elapsed'],
                connection=rows.get('begin',{}).get('CCUIConnectivityModuleViewController'),
                glass=glass, children=diag['first81']['calls'].get('child_appearance'),
                fences=[writes[0]['fence'],writes[-1]['fence']],
                post_intervals=gaps, median_gap=median(gaps) if gaps else None,
                post_render=[r['render'] for r in post], layer_errors=result['layer_errors'])


if __name__ == '__main__':
    versions = sys.argv[1:] or ['z82','z84','z85b','z86']
    data = json.loads((DIST/(versions[-1]+'-comparison.json')).read_text(encoding='utf8'))
    for version in versions:
        print(version, json.dumps(check(version,data[version]),ensure_ascii=False))
