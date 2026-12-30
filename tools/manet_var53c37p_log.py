"""Correlate per-frame drawer budgets with input and changed frames."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
from manet_var53c37o_log import check as previous, distribution


def check(s):
    report = previous(re.sub(r' cap=\d+ workers=\d+ begin=', ' begin=', s))
    frames = {}
    for line in re.findall(r'desk37 p=[1-7] n=\d+ [^\r\n]*? cap=\d+ workers=\d+ [^\r\n]*? done=\d+', s):
        row = {k:int(v) for k,v in re.findall(r'(\w+)=(\d+)', line)}
        if frames.setdefault(row['n'], row) != row:
            raise ValueError('conflicting frame numbers')
    report['over_budget'] = [n for n,x in frames.items() if x['workers'] > x['cap']]
    report['drawers'] = {}
    for phase in range(2, 8):
        rows = [x for _,x in sorted(frames.items()) if x['p'] == phase]
        changed = [x for x in rows if x['k'] and 0 < x['px'] < 4608000 and x['n'] % 120]
        report['drawers'][phase] = dict(
            counts=Counter(f"{x['cap']}/{x['workers']}" for x in rows),
            partial_dt_ms=distribution([x['dt']/1000 for x in changed]),
            partial_late=[x['n'] for x in changed if x['dt'] > 50000],
            zero_pixel_late=[x['n'] for x in rows if x['k'] and not x['px'] and x['dt'] > 50000])
    return report


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')), indent=2))
