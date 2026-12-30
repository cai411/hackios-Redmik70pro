"""Use kernel completion time relative to lift, including long gaps across 1.3s."""
import json
from pathlib import Path
import re
import sys
from manet_var53c37l_log import check as previous, distribution


def windows(s):
    lifts = {}
    for sec, frac, i in re.findall(r'\[\s*(\d+)\.(\d{6})\]: manet-c30: auto37 up=([012]) ms=\d+ count=26', s):
        stamp = int(sec)*1000000 + int(frac)
        if lifts.setdefault(3+2*int(i), stamp) != stamp:
            raise ValueError('ambiguous lift')
    rows = {}
    for line in re.findall(r'desk37 p=[1-7] n=\d+ k=\d+ px=\d+[^\r\n]*? done=\d+', s):
        r = {k:int(v) for k,v in re.findall(r'(\w+)=(\d+)', line)}
        if not {'dt','gap'} <= r.keys():
            continue
        if rows.setdefault(r['n'], r) != r:
            raise ValueError('frame conflict')
    groups = {k:[] for k in ('swipe','settle','tail','tail3','tail5','tail7')}
    for n,r in sorted(rows.items()):
        p = r['p']
        if p in (2,4,6):
            groups['swipe'].append(r)
        elif p in lifts:
            elapsed = r['done'] - lifts[p]
            if 0 <= elapsed < 1300000:
                groups['settle'].append(r)
            if 1300000 <= elapsed < 2200000:
                groups['tail'].append(r)
                groups['tail'+str(p)].append(r)

    def stats(g):
        # Full redraws can be forced even without a source change.
        active = [r for r in g if r['k'] and 0 < r['px'] < 4608000 and r['n']%120]
        return dict(n=len(g), late=sum(r['dt']>50000 for r in g),
                    unchanged=sum(r['k'] and not r['px'] for r in g),
                    partial=len(active), partial_late=sum(r['dt']>50000 for r in active),
                    interval=distribution([r['dt']/1000 for r in g]),
                    partial_interval=distribution([r['dt']/1000 for r in active]),
                    long_frames=[[r['n'],r['dt'],r['gap'],r['px']] for r in g if r['dt']>50000])
    return dict(lifts=len(lifts), frames=len(rows), **{k:stats(g) for k,g in groups.items()})


def check(s):
    r = previous(s)
    r['windows'] = windows(s)
    r['focus_bridged'] = [x[1:] for x in r['focus']] == [(1,12,15),(0,12,15)]
    return r


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
