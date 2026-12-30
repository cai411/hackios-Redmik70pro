"""Assign completions to disjoint receipt intervals, without inferring causality."""
from pathlib import Path
import json,sys
from manet_z97_pacing import measure

ROOT=Path(__file__).resolve().parents[1]


def receipts(data,phase):
    continuity=data['continuity76']
    timeline=data['timeline55']
    if (data['errors'] or continuity['errors'] or timeline['errors'] or
            data['checks78'] or data['checks79'] or not data['target_accounting']['verified']):
        raise ValueError('unverified input')
    metrics=measure(data,phase)
    selection=continuity['phases'][phase]
    expected=data['current76'][phase]
    indexed={j['job']:j for j in timeline['jobs']}
    ids=selection['job_numbers']
    jobs=[indexed[i] for i in ids]
    if not (len(indexed)==len(timeline['jobs']) and len(set(ids))==len(ids)==expected['ok']==expected['jobs']
            and all(j['end']-j['start']==j['us'] and j['w']==816 for j in jobs)
            and sum(j['us'] for j in jobs)==expected['us']
            and sum(j['w']*j['h'] for j in jobs)==expected['area']):
        raise ValueError('job mismatch')
    t=data['timing']
    held=t['phases'][phase]['held']
    start,end=held['start_us'],held['stop_us']
    after_pan=start+data['pan80']['end'] if phase=='8' else start
    writes=[r for r in t['rows'] if r['fence'] and start<=r['end']<end]
    if len(writes)!=held['updates'] or len(writes)!=selection['writes']:
        raise ValueError('receipt mismatch')
    rows=[]
    prev=start
    for row in writes:
        right=row['end']
        if right<=prev:raise ValueError('out of order completion')
        finished=[j['job'] for j in jobs if prev<=j['end']<right]
        # Render start timestamps may precede the preceding receipt. Use
        # half-open receipt intervals instead to avoid counting calls twice.
        call_us=sum(max(0,min(j['end'],right)-max(j['start'],prev)) for j in jobs)
        rows.append(dict(frame=row['frame'],first_us=right-start,delta_us=right-prev,
                         render_us=row['render'],after_us=row['after'],pixels=row['pixels'],
                         large=row['pixels']>=1000000 and row['begin']>=after_pan,
                         jobs=finished,call_us=call_us))
        prev=right
    if sum(r['large'] for r in rows)!=metrics['n_large']:
        raise ValueError('large update mismatch')
    if sum(r['call_us'] for r in rows)>expected['us']:
        raise ValueError('double-counted CA23 time')
    return dict(held_us=end-start,wait_us=expected['us'],updates=rows,
                outside=[j['job'] for j in jobs if not start<=j['end']<prev],
                tail_us=end-prev)


if __name__=='__main__':
    version=sys.argv[1]
    runs=json.loads((ROOT/'dist'/f'{version}-comparison.json').read_text(encoding='utf8'))
    print(json.dumps({p:receipts(runs[version],p) for p in '468'},indent=2))
