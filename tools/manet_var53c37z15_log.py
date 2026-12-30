"""Check two ordered NativeMetal commits, both hardware receipts and the reused texture."""
import json
import re
import struct
import sys
from pathlib import Path

from manet_var53c37z8_log import records
from manet_var53c37z9_log import check as baseline
from manet_var53c37z14_log import digest


def reference():
    # Independent scanline rasterization. The width grows two pixels every
    # second scanline. Use the opposite color at every position in frame 2.
    first = []
    for y in range(64):
        half = (y - 7) // 2 if 8 <= y < 56 else 0
        first.extend(0xffff0000 if 32 - half <= x < 32 + half else 0xff0000ff
                     for x in range(64))
    second = [v ^ 0x00ff00ff for v in first]
    if first.count(0xffff0000) != 1152 or len(first) != 4096:
        raise ValueError("bad reference geometry")
    src = [0x53100000 ^ i for i in range(32768)]
    src[4096:4108] = struct.unpack('<12I', struct.pack(
        '<12f', 0, .75, 0, 1, -.75, -.75, 0, 1, .75, -.75, 0, 1))
    dst = [0x75100000 ^ i for i in range(32768)]
    dst[4096:8192] = second
    # This digest is for the validated second manifest's full 128 KiB IB BO.
    return [digest(first), digest(second)], {1: digest(src), 2: digest(dst), 3: 'c8e58b53'}


def console(text):
    """Only associate GPU service lines with the draw that encloses them."""
    drawing = False
    for line in text.splitlines():
        m = re.search(r'manet-(z15[ku]?|z12k|z10k|gpu): (.*)', line)
        if not m or re.search(r'\[\s*\d+(?:\.\d+)?\]:\s*$', line[:m.start()]):
            continue
        name, body = m[1], m[2].strip()
        if name == 'z15' and body.startswith('staged='):
            drawing = True
        if name == 'z15' and body.startswith('ticket='):
            drawing = False
        if name == 'gpu' and not (drawing and body.startswith(
                ('c19 submit=', 'c1 fence=5 ', 'c17 detached='))):
            continue
        yield name + ' ' + body


def render(text):
    hashes, final = reference()
    rows = list(console(text))
    report = dict(verified=False, expected_hashes=hashes, events=rows, frames=[])
    events = iter(rows)

    def expect(want):
        actual = next(events, None)
        if actual != want:
            raise ValueError(f'expected {want}, saw {actual}')

    def pixels(frame):
        red, blue = [(0, 0), (1152, 2944), (2944, 1152)][frame]
        return f'red={red} blue={blue} bad=0 vertex_bad=0 guard_bad=0'

    try:
        # A timestamped tail may repeat console evidence but cannot replace
        # missing events or contradict a receipt from the primary transcript.
        for tag in ('z15', 'z15k', 'z15u', 'z12k', 'z10k'):
            records(text, f'manet-{tag}:')
        for handle, va in enumerate(('1001e0000', '1001c0000', '1001a0000'), 1):
            expect(f'z10k alloc={handle} bytes=131072 span=131072')
            expect(f'z10k stage={handle} va={va} pages=32 published=0')
        expect('z15u va=1001e0000,1001c0000,1001a0000')
        for frame, stamp, prior in ((1, 5, 0), (2, 6, 5)):
            expect('z15u cb=NMV2CommandBuffer encoder=NMV2RenderCommandEncoder pso=NMV2RenderPipelineState')
            expect(f'z15u commit frame={frame} 64x64 bgra8 vertices=3 before={prior}')
            expect(f'z15k method=21 queue=2 seq={frame} ib=3 bytes=3980 accesses=2 snapshot=1')
            expect(f'z15 image={frame-1} {pixels(frame-1)}')
            expect('z15 staged=5 guards=59 detached=1')
            expect(f'gpu c19 submit={stamp} bg=0xff317091 previous={stamp-1}')
            before = next(events, '')
            if not re.fullmatch(r'z15 framed=72 bv_before=0 sram=(0|0x[0-9a-f]+)', before):
                raise ValueError(f'unexpected frame prologue: {before}')
            expect('z15 ib=995 draw=3 target=1001c4000 prior=4')
            # This is the per-wake local fence. BR and BV independently
            # write the monotonically increasing Metal ticket below.
            expect('gpu c1 fence=5 actual=5 r=382 w=382 shadow=382 fault=0 intr=0 prot=0 fsr=0x400')
            expect('z15 br=382 ib=0x61044000 rem=0 roq=0 bv=382 ib=0x61044000 '
                   f'rem=0 roq=0 sram=0x1 bv_fence={stamp}')
            expect(f'z15 retired={stamp} r=382 w=382')
            expect('gpu c17 detached=1 fault_mask=0x23 halt=0 ack=0x3 pinned=1')
            expect(f'z15 image={frame} {pixels(frame)}')
            expect(f'z15 ticket={stamp} fence={stamp} reset=1 drain=1 removed=1 branch=0 irq=0')
            expect('z15k draw_ok=1')
            expect(f'z12k reply={stamp} bytes=8')
            expect(f'z12k wait={stamp} timeout=0 retired=1')
            expect(f'z12k wait={stamp} timeout=1000000000 retired=1')
            expect(f'z15u status=4 error=0 rust_fence={stamp}')
            expect(f'z15u {pixels(frame)} hash={hashes[frame-1]}')
            expect(f'z15u retired={frame} same_buffers=1')
            report['frames'].append(dict(frame=frame, fence=stamp, hash=hashes[frame-1],
                                         red=1152 if frame==1 else 2944,
                                         blue=2944 if frame==1 else 1152, bad=0))
        tail = list(events)
        if [r for r in tail if r.startswith('z15u ')] != ['z15u released=1,1,1,1']:
            raise ValueError('texture or BO release not confirmed')
        events = iter(r for r in tail if not r.startswith('z15u '))
        while final:
            row = next(events, '')
            unmap = re.fullmatch(r'z10k unmap=([123]) lookups=2 hash=([0-9a-f]{8})', row)
            if not unmap or final.pop(int(unmap[1]), None) != unmap[2]:
                raise ValueError('unexpected final BO digest or release: '+row)
            if not final:
                expect('z10k tables_released=1 remaining=0')
            expect(f'z10k free={unmap[1]} auto=0 live={len(final)} refs=1')
        if next(events, None) is not None:
            raise ValueError('extra events')
        report.update(verified=True, same_buffers=True, pixels_checked=8192, live=0)
    except ValueError as exc:
        report['error'] = str(exc)
    return report


def check(text):
    report = baseline(text, 262144)
    draw = render(text)
    report.update(render_z15=draw, verified_z15=report['verified_z9'] and draw['verified'])
    return report


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(encoding='utf8', errors='replace')), indent=2))
