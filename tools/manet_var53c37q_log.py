"""Count all phase-tagged frames even if a lift timestamp is missing."""
import json
from pathlib import Path
import re
import sys
from manet_var53c37p_log import check as previous


def check(s):
    report = previous(s)
    frames = {}
    for line in re.findall(r'desk37 p=[2-7] n=\d+ [^\r\n]*? done=\d+', s):
        row = {k:int(v) for k,v in re.findall(r'(\w+)=(\d+)', line)}
        if frames.setdefault(row['n'], row) != row:
            raise ValueError('conflicting frame numbers')
    report['phase_frames'] = {}
    for phase in range(2, 8):
        rows = [x for _,x in sorted(frames.items()) if x['p'] == phase]
        report['phase_frames'][phase] = dict(
            n=len(rows),
            max_us=max((x['dt'] for x in rows), default=None),
            late=[x['n'] for x in rows if x['dt'] > 50000],
            full=[x for x in rows if x['px'] == 4608000])
    return report


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')), indent=2))
