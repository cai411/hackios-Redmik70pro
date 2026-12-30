"""Correlate one v2 Method 21 reply and both Method 6 calls with z11 hardware evidence."""
import json
from pathlib import Path
import re
import sys

from manet_var53c37z8_log import records
from manet_var53c37z9_log import check as baseline
from manet_var53c37z11_log import copy_evidence, expected_digest, normalize


def ib_digest(capacity=16384):
    words = []
    for page in range(24):
        offset = 4096 * page
        words.extend([0x70758005, 1024, 0x1e4000 + offset, 1, 0x1c4000 + offset, 1])
    value = 2166136261
    for word in words + [0] * (capacity // 4 - len(words)):
        value = ((value ^ word) * 16777619) & 0xffffffff
    return f'{value:08x}'


def submission(text, *, dedicated=False, metal=False):
    capacity = 131072 if dedicated else 16384
    rows = []
    for line in text.splitlines():
        hit = re.search(r'manet-(z10k?|z11[ku]?|z12[ku]|z13):\s*(.*)', line)
        if hit and not re.search(r'\[\s*\d+(?:\.\d+)?\]:\s*$', line[:hit.start()]):
            rows.append(hit[1] + ' ' + hit[2].strip())
    result = dict(verified=False, rows=rows, ib_capacity=capacity, expected_ib_hash=ib_digest(capacity))
    try:
        for tag in ('z10', 'z10k', 'z11', 'z11u', 'z11k', 'z12k', 'z12u'):
            records(text, 'manet-' + tag + ':')
        def expect(value):
            actual = pending.pop(0) if pending else None
            if actual != value:
                raise ValueError(f'expected {value}, saw {actual}')

        pending = rows.copy()
        expect('z10 begin bytes=131072')
        for handle, address in [(1, '1001e0000'), (2, '1001c0000')]:
            expect(f'z10k alloc={handle} bytes=131072 span=131072')
            expect(f'z10k stage={handle} va={address} pages=32 published=0')
        expect('z10 a=1 b=1 cpu=1 va=1001e0000,1001c0000')
        expect('z10 words=65536 dirty=0 bad=0 hash=e59e1dc5,219e1dc5')
        expect(f'z10k alloc=3 bytes={capacity} span={capacity}')
        stage = re.fullmatch(rf'z10k stage=3 va=([0-9a-f]+) pages={capacity // 4096} published=0', pending[0] if pending else '')
        if not stage or not 0x100000000 <= int(stage[1], 16) <= 0x1001c0000 - capacity or int(stage[1], 16) % 4096:
            raise ValueError('missing or invalid instruction buffer staging')
        pending.pop(0)
        if metal:
            expect(f'z13 cb=NMV2CommandBuffer encoder=NMV2BlitCommandEncoder ib={stage[1]}')
            expect('z13 commit bytes=98304 offset=16384 before=0')
        else:
            expect(f'z12u ib={stage[1]} bytes=576 before_reject=1 invalid_reject=1')
        expect('z12k method=21 queue=2 seq=1 ib=3 bytes=576 accesses=2 snapshot=1')
        # copy_evidence checks the complete packet, hardware fence and drain sequence.
        while pending and pending[0].startswith('z11 '):
            pending.pop(0)
        expect('z11k fixed_copy=1')
        expect('z12k reply=5 bytes=8')
        if not metal:
            expect('z12u submit=0 reply=8 fence=5')
        expect('z12k wait=5 timeout=0 retired=1')
        expect('z12k wait=5 timeout=1000000000 retired=1')
        if metal:
            expect('z13 completed=4 error=0 rust_fence=5')
        else:
            expect('z12u poll=0 wait=0 future_reject=1 replay_reject=1')

        # IOKit may defer unmaps until after the autorelease pool exits.
        readback = 'z11u rc=0 close=0 src_bad=0 dst_bad=0 guard_bad=0 hash=' + expected_digest()
        if metal:
            readback = 'z13 rc=0 src_bad=0 dst_bad=0 guard_bad=0 hash=' + expected_digest()
        released = 'z10 objects_released=1,1'
        if [row for row in pending if not row.startswith('z10k ')] != [readback, released]:
            raise ValueError('user readback or object release')
        pending = [row for row in pending if row.startswith('z10k ')]
        hashes = {1: 'e59e1dc5', 2: expected_digest(), 3: result['expected_ib_hash']}
        while hashes:
            unmap = re.fullmatch(r'z10k unmap=([123]) lookups=2 hash=([0-9a-f]{8})', pending[0] if pending else '')
            if not unmap or hashes.pop(int(unmap[1]), None) != unmap[2]:
                raise ValueError('unexpected BO unmap or digest')
            pending.pop(0)
            if not hashes:
                expect('z10k tables_released=1 remaining=0')
            expect(f'z10k free={unmap[1]} auto=0 live={len(hashes)} refs=1')
        if pending:
            raise ValueError('extra BO records')
        result.update(verified=True, ib_va=stage[1], fence=5, waits=2, live=0, remaining=0)
    except ValueError as error:
        result['error'] = str(error)
    return result


def check(text, *, dedicated=False):
    text = normalize(text)
    report = baseline(text, 262144)
    copy = copy_evidence(text)
    submit = submission(text, dedicated=dedicated)
    report.update(copy_z11=copy, submit_z12=submit,
                  verified_z12=report['verified_z9'] and copy['verified'] and submit['verified'])
    if dedicated:
        report['verified_z12a'] = report['verified_z12']
    return report


if __name__ == '__main__':
    path = Path(sys.argv[1])
    print(json.dumps(check(path.read_text(errors='replace'), dedicated='var53c37z12a-' in path.name), indent=2))
