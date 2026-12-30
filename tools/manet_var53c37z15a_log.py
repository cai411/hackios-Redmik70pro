"""Verify four original touch replies independently of the kernel's circular log."""
import json
from pathlib import Path
import re
import sys

from manet_var53c37z15_log import check as z15


FIELDS = 'pid raw merge drop wake pass down move up fail live late peak_us'.split()
PREFIX = 'manet-c30: ack37 '
ACK = re.compile(PREFIX + ' '.join(k + r'=(\d+)' for k in FIELDS))
HID = re.compile(r'manet-c30: hid37 raw=(\d+) merged=0 wake=0 passed=(\d+) max=\d+ late=0 sum=\d+ peak=\d+')
MSG = '--- kernel message buffer ---'


def receipts(text):
    # No replay (including the loader's own "kept lines") may fill a gap.
    before, _, tail = text.partition(MSG)
    primary = before.split('--- kept lines (', 1)[0].split('--- loader_return_after expired', 1)[0]
    replies, lines, hid = [], [], []
    kernel = [dict(zip(FIELDS, map(int, m.groups()))) for m in ACK.finditer(tail)]
    copies = [row['raw'] for row in kernel]
    result = dict(verified=False, primary=replies, lines=lines, hid=hid, kernel_raw=copies)
    # Binary console fragments may contain control bytes that splitlines()
    # treats as extra line breaks. Match the raw log's LF line numbers.
    for n, line in enumerate(primary.split('\n'), 1):
        line = line.removesuffix('\r')
        if PREFIX in line:
            match = ACK.fullmatch(line)
            if not match:
                return dict(result, error=f'incomplete or prefixed primary ack37 at line {n}')
            replies.append(dict(zip(FIELDS, map(int, match.groups()))))
            lines.append(n)
        elif line.startswith('manet-c30: hid37 raw='):
            match = HID.fullmatch(line)
            if not match or match[1] != match[2]:
                return dict(result, error=f'invalid hid37 at line {n}')
            hid.append(int(match[1]))
    if hid != [26, 52, 78, 104] or len(replies) != 4:
        return dict(result, error='expected four live ack37 and four hid37 groups')
    peak = 0
    for i, row in enumerate(replies, 1):
        if not (row['pid'] == replies[0]['pid'] > 0 and row['raw'] == row['pass'] == hid[i-1]
                and row['down'] == row['up'] == i and row['move'] == i * 24
                and row['peak_us'] >= peak and not any(row[k] for k in
                    ('merge', 'drop', 'wake', 'fail', 'live', 'late'))):
            return dict(result, error=f'bad live counters at group {i}')
        peak = row['peak_us']
    # The first line of the circular tail can start mid-record. Every complete
    # copy that survived must be identical to the corresponding live receipt.
    for row in kernel:
        if row not in replies:
            return dict(result, error='conflicting kernel receipt')
    if copies and copies != hid[-len(copies):]:
        return dict(result, error='kernel receipts out of order or incomplete within tail')
    return dict(result, verified=True)


def check(text):
    report = z15(text)
    proof = receipts(text)
    report['ack_z15a'] = proof
    report['verified_z15a'] = bool(proof['verified'] and proof['primary'] == report['acks']
                                  and report['hid_verified'] and report['verified_z5a']
                                  and report['verified_z15'])
    return report


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(encoding='utf8', errors='replace')), indent=2))
