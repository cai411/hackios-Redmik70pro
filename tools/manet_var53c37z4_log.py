"""Keep z3's full-stream gate and correlate GPU availability with first DOWN."""
import json
from pathlib import Path
import re
import sys
from statistics import median
from manet_var53c37z3_log import check as previous


def onset(s, stream):
    def rows(pattern):
        return sorted(set(re.findall(r'manet-z4: ' + pattern + r'(?=\s|$)',s)))
    ready = rows(r'ready at=(\d+)')
    down = rows(r'down ms=(\d+) due=(\d+) at=(\d+)')
    names = 'frame start submit end active allowed ready now req sid at'.split()
    events = [dict(zip(names,map(int,r))) for r in rows(' '.join(k+r'=(\d+)' for k in names))]
    first = [r for r in events if r['req']==1]
    gaps = [r for r in events if not r['req']]
    for r in gaps:
        if not r['active']:
            reason = 'inactive_snapshot'
        elif r['submit'] < 2 <= r['end']:
            reason = 'phase_boundary'
        elif not r['now']:
            reason = 'worker_off'
        else:
            reason = 'unresolved'
        r['observation'] = reason
    ok = len(ready)==len(down)==len(first)==1
    lead = int(down[0][2])-int(ready[0]) if ok else None
    coverage = stream['coverage']
    ok = bool(ok and lead>=0 and int(down[0][0])>=int(down[0][1])>=244000
              and first[0]['frame']==coverage['first_submit_frame']
              and first[0]['active']==first[0]['now']==1 and first[0]['submit']>=2
              and not gaps and not coverage['uncovered'] and coverage['recorded']>0)
    return dict(ready_us=ready, down=down, lead_us=lead, first=first, gaps=gaps, verified=ok)


def timing(s, stream):
    """Compare intervals on matched swaps. GPU work overlaps the draw interval."""
    frames={}
    for line in re.findall(r'desk37 p=[2-9] n=\d+ [^\r\n]*? done=\d+',s):
        r={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)}
        if frames.setdefault(r['n'],r)!=r:
            raise ValueError('conflicting swap')
    def summary(values):
        a=sorted(values)
        return dict(p50=median(a),p95=a[(95*len(a)-1)//100],maximum=a[-1]) if a else {}
    jobs={j['f']:j for j in stream['jobs'].values()}
    result={}
    for label,phases in [('all',range(2,10)),('first',[2]),('downward',[8,9])]:
        rows=[r for r in frames.values() if r['p'] in phases]
        slow=[r for r in rows if r['dt']>50000]
        spans=[(jobs[r['n']]['retired']-jobs[r['n']]['kick'])/1000
               for r in rows if r['n'] in jobs]
        result[label]=dict(frames=len(rows),slow=len(slow),
            slow_gap_over_50ms=sum(r['gap']>50000 for r in slow),
            slow_gap_share=sum(r['gap'] for r in slow)/sum(r['dt'] for r in slow) if slow else None,
            gpu_us=summary(spans),**{k+'_us':summary(r[k] for r in rows) for k in ('dt','gap','total')})
    return result


def check(s):
    report=previous(s)
    report['onset']=onset(s,report['stream'])
    report['z4_timing']=timing(s,report['stream'])
    report['verified_z4']=report['verified_z3'] and report['onset']['verified']
    return report


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
