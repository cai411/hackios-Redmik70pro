"""Frame cadence and worker timings in microseconds for four gestures."""
import json
import re
from pathlib import Path
from statistics import median
import sys
from manet_var53c37w_log import check as previous
from manet_var53c37r_log import fields


def spread(values):
    ordered = sorted(values)
    if not ordered:
        return None
    return dict(n=len(ordered),median=median(ordered),p95=ordered[(95*len(ordered)-1)//100],
                peak=ordered[-1],over50=sum(v>50000 for v in ordered))


def check(s):
    r = previous(s)
    stream = r['stream']
    frames = {}
    for line in re.findall(r'desk37 p=[2-9] n=\d+ [^\r\n]*? done=\d+',s):
        x = fields(line)
        frames[x['n']] = x
    takes = {}
    for line in re.findall(r'showV n=\d+ [^\r\n]*? waitX=\d+',s):
        x = fields(line)
        if x['n'] in stream['shown'] and stream['shown'][x['n']]['f']==x['f']:
            takes[x['n']] = x['waitX']
    # The first dt crosses the preceding idle period.
    ordered = [frames[n] for n in sorted(frames)]
    active = ordered[1:]
    jobs = list(stream['jobs'].values())
    r['timings_us'] = dict(
        first_dt=ordered[0]['dt'] if ordered else None,
        interval=spread(x['dt'] for x in active),
        gap=spread(x['gap'] for x in active),
        swap=spread(x['end']-x['begin'] for x in active if x['begin']),
        draw=spread(x['total'] for x in active),
        capture=spread(x['cmp'] for x in active),
        take=spread(takes.values()),
        fence=spread((x['retired']-x['kick'])/1000 for x in jobs),
        verify=spread((x['ready']-x['retired'])/1000 for x in jobs),
        ready=spread((x['ready']-x['kick'])/1000 for x in jobs))
    r['worker'] = sorted(set(re.findall(r'loadX cpu=(-?\d+) jobs=(\d+) verify_ns=(\d+)',s)))
    return r


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
