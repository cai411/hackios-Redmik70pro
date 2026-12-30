"""Check the z14 draw and the separate A750 BV fence on the same submission."""
import json
from pathlib import Path
import re
import sys

from manet_var53c37z8_log import records
from manet_var53c37z14_log import check as baseline


def frame(text):
    report = dict(verified=False)
    try:
        rows = records(text, 'manet-z14a:')
        report['events'] = rows
        sequence = []
        for line in text.splitlines():
            m = re.search(r'manet-(z14a: .*|z14: ib=.*|gpu: c1 fence=5 .*|z14: retired=.*)', line)
            if not m or re.search(r'\[\s*\d+(?:\.\d+)?\]:\s*$', line[:m.start()]):
                continue
            row = m[1].strip()
            if row.startswith('z14a: framed='):
                sequence.append([])
            if sequence and len(sequence[-1]) < 5:
                sequence[-1].append(row)
        if len(rows) != 2 or len(sequence) != 1:
            raise ValueError('expected one framed submission and two diagnostics')
        if not re.fullmatch(r'framed=67 bv_before=0 sram=(?:0|0x[0-9a-f]+)', rows[0]):
            raise ValueError('unexpected frame size or stale BV fence')
        m = re.fullmatch(r'br=(\d+) ib=(\w+) rem=(\d+) roq=(\d+) bv=(\d+) ib=(\w+) '
                         r'rem=(\d+) roq=(\d+) sram=(\w+) bv_fence=(\d+)', rows[1])
        if not m:
            raise ValueError('missing BR/BV register snapshot')
        names = ('br', 'br_ib', 'br_rem', 'br_roq', 'bv', 'bv_ib', 'bv_rem', 'bv_roq',
                 'sram', 'bv_fence')
        regs = dict(zip(names, (int(x, 0) for x in m.groups())))
        report['registers'] = regs
        if regs['br'] != 382 or regs['bv_fence'] != 5 or not (regs['sram'] & 1):
            raise ValueError('BR, BV fence or SRAM not ready')
        if sequence[0] != [
            'z14a: ' + rows[0],
            'z14: ib=995 draw=3 target=1001c4000 prior=4',
            'gpu: c1 fence=5 actual=5 r=382 w=382 shadow=382 fault=0 intr=0 prot=0 fsr=0x400',
            'z14a: ' + rows[1],
            'z14: retired=5 r=382 w=382',
        ]:
            raise ValueError('BR/BV evidence out of order')
        report['verified'] = True
    except ValueError as exc:
        report['error'] = str(exc)
    return report


def check(text):
    report = baseline(text)
    report['frame_z14a'] = frame(text)
    report['verified_z14a'] = report['verified_z14'] and report['frame_z14a']['verified']
    return report


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(encoding='utf-8', errors='replace')), indent=2))
