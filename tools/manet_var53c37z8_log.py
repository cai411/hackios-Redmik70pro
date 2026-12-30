"""Validate z8 queue handles across user replies and kernel retirements."""
import json
from pathlib import Path
import re
import struct
import sys

from manet_var53c37z7_log import check as baseline


PARAMS = (2, 39, 36, 0, 0)
DEVICE = (0x43051401, 0x300000, 0x1000000, 0x1FFFFFFFFF000,
          0x100000000, 0x200000, 0, 0, 0, 4, 0, 0)
FORMATS = {1: '<4IQ', 15: '<2I4Q6I', 11: '<Q', 8: '<2Q', 12: '<'}


def records(s, tag):
    """A timestamped kernel log tail can repeat some of the console lines."""
    console, replay = [], []
    for line in s.splitlines():
        prefix, sep, message = line.partition(tag)
        if not sep:
            continue
        row = message.strip()
        if tag == 'manet-z8k:' and not row.startswith(('create=', 'retire=')):
            continue
        if re.search(r'\[\s*\d+(?:\.\d+)?\]:\s*$', prefix):
            replay.append(row)
        else:
            console.append(row)
    if not console:
        return replay
    # Don't stitch partial transcripts together to manufacture a passing run.
    it = iter(console)
    if any(row not in it for row in replay):
        raise ValueError('conflicting replay for ' + tag)
    return console


def queue_evidence(s):
    report = dict(verified=False, rounds=[], cleanup=None)
    try:
        user = records(s, 'manet-z8:')
        kernel = records(s, 'manet-z8k:')
        report.update(user=user, kernel=kernel)
        lines = iter(user)

        def expect(pattern):
            line = next(lines, '')
            match = re.fullmatch(pattern, line)
            if not match:
                raise ValueError(f'expected {pattern}, got {line!r}')
            return match

        def reply(method):
            fmt = FORMATS[method]
            size = struct.calcsize(fmt)
            data = f'[0-9a-fA-F]{{{2*size}}}' if size else '-'
            m = expect(f'method={method} bytes={size} data=({data})')
            return struct.unpack(fmt, bytes.fromhex(m[1])) if size else ()

        handles = []
        previous = 0
        for n in (1, 2):
            expect(f'round={n} open=0 probe=0')
            if reply(1) != PARAMS:
                raise ValueError(f'round {n} ABI parameters')
            if reply(15) != DEVICE:
                raise ValueError(f'round {n} device info')
            handle, = reply(11)
            faults, suspends = reply(8)
            report['rounds'].append(dict(handle=handle, faults=faults, suspends=suspends))
            if faults or suspends < previous:
                raise ValueError(f'round {n} status')
            previous = suspends
            handles.append(handle)
            reply(12)
            expect(f'round={n} close=0')
        cleanup = int(expect(r'cleanup=([0-9]{1,20}) close=0')[1])
        report['cleanup'] = cleanup
        handles.append(cleanup)
        if next(lines, None) is not None:
            raise ValueError('extra user records')
        # UINT64_MAX is the client's closed sentinel, never a live queue.
        if not all(0 < h < 2**64-1 for h in handles) or len(set(handles)) != 3:
            raise ValueError('invalid or reused handle')
        expected = []
        for handle in handles:
            expected.extend([f'create={handle}', f'retire={handle} auto={int(handle == cleanup)}'])
        if kernel != expected:
            raise ValueError('kernel queue lifecycle differs from client transcript')
        report['verified'] = True
    except ValueError as error:
        report['error'] = str(error)
    return report


def check(s):
    d = baseline(s)
    d['queue_z8'] = queue_evidence(s)
    # Queue-only verdict. Retain the separate warm-up, HID and Metal evidence.
    d['verified_z8'] = d['queue_z8']['verified']
    return d


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')), indent=2))
