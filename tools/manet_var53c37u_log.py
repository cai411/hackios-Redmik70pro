"""Check isolated source-over results, including fences, guard words and reset."""
import json
from pathlib import Path
import re
import sys
from manet_var53c37s_log import check as previous
from manet_var53c37r_log import fields


def blend(s):
    rows = {}
    pattern = (r'blendU mode=\d+ live=\d+ pixels=\d+ diff=\d+ bad=\d+ max=\d+ '
               r'edges=\d+ endpoints=\d+ guard=\d+ fence=\d+ gpu_ns=\d+ cpu_ns=\d+')
    for line in re.findall(pattern, s):
        row = fields(line)
        if rows.setdefault(row['mode'], row) != row:
            raise ValueError('conflicting blend records')
    valid = set(rows) == {0, 1, 2} and set(re.findall(r'blendU pass=(\d+)', s)) == {'1'}
    for mode, row in rows.items():
        valid &= (row['live'] == 8 and row['pixels'] == (828*56 if mode == 1 else 1440*100)
                  and row['diff'] <= row['pixels'] and row['max'] <= (1 if mode == 1 else 2)
                  and bool(row['diff']) == bool(row['max']) and row['fence'] == 0x3700 + mode
                  and not (row['bad'] or row['edges'] or row['endpoints'] or row['guard'])
                  and row['gpu_ns'] > 0 and row['cpu_ns'] > 0)
    return dict(verified=valid and bool(re.search(r'c32 done=8 restored=382\b', s)), modes=rows)


def check(s):
    # c25 expects an exact command sequence. Remove only our complete
    # validated extension between the last batch and c32's ring reset.
    result = blend(s)
    legacy = s
    if result['verified']:
        expected = ['manet-gpu: blendU ' + ' '.join(f'{k}={v}' for k,v in result['modes'][i].items())
                    for i in range(3)] + ['manet-gpu: blendU pass=1']
        # Display records can interleave. Keep every non-blend line intact.
        events = re.findall(r'(?m)^manet-gpu: (?:c32 batch=8 |blendU |c32 done=)[^\r\n]*',s)
        result['verified'] = (len(events) == 6 and events[0].startswith('manet-gpu: c32 batch=8 ')
                              and events[1:5] == expected and events[-1] == 'manet-gpu: c32 done=8 restored=382'
                              and 'blendU first=' not in s)
        if result['verified']:
            for line in expected:
                legacy = legacy.replace(line,'')
    report = previous(legacy)
    report['blend'] = result
    report['verified_u'] = result['verified'] and report['gpu']['verified'] and report['hid_verified']
    return report


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
