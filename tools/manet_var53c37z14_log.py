"""Check the private render pass, one GPU submission and independent BGRA readback."""
import json
import re
import struct
import sys
from pathlib import Path
from manet_var53c37z9_log import check as baseline


def digest(words):
    value = 2166136261
    for word in words:
        value = ((value ^ word) * 16777619) & 0xffffffff
    return f'{value:08x}'


def reference():
    # Evaluate all three oriented edges at pixel centres in doubled coordinates.
    corners = [(64,16),(16,112),(112,112)]
    def contains(x,y):
        return all((bx-ax)*(y-ay) < (by-ay)*(x-ax)
                   for (ax,ay),(bx,by) in zip(corners,corners[1:]+corners[:1]))
    pixels = [0xffff0000 if contains(2*x+1,2*y+1) else 0xff0000ff
              for y in range(64) for x in range(64)]
    assert pixels.count(0xffff0000)==1152
    vertices = struct.unpack('<12I',struct.pack('<12f',0,.75,0,1,-.75,-.75,0,1,.75,-.75,0,1))
    source = [0x53100000^i for i in range(32768)]
    target = [0x75100000^i for i in range(32768)]
    source[4096:4108] = vertices
    target[4096:8192] = pixels
    return digest(pixels), {1:digest(source),2:digest(target),3:'9b0d2fde'}


def render(text):
    image_hash, bo = reference()
    transcript = []
    in_draw = False
    for line in text.splitlines():
        match = re.search(r'manet-(z14[ku]?|z12k|z10k|gpu): (.*)',line)
        if not match or re.search(r'\[\s*\d+(?:\.\d+)?\]:\s*$',line[:match.start()]):
            continue
        if match[1]=='z14' and match[2].startswith('staged='):
            in_draw = True
        if match[1]=='z14' and match[2].startswith('after=1'):
            in_draw = False
        if match[1]=='gpu':
            if not in_draw or not match[2].startswith(('c19 submit=5 ','c1 fence=5 ','c17 detached=')):
                continue
        transcript.append(match[1]+' '+match[2].strip())
    report = dict(verified=False,expected_hash=image_hash,events=transcript)
    events = iter(transcript)
    def expect(want):
        row = next(events,None)
        if row!=want:
            raise ValueError(f'expected {want}, saw {row}')
    try:
        for handle,va in enumerate(('1001e0000','1001c0000','1001a0000'),1):
            expect(f'z10k alloc={handle} bytes=131072 span=131072')
            expect(f'z10k stage={handle} va={va} pages=32 published=0')
        expect('z14u va=1001e0000,1001c0000,1001a0000')
        expect('z14u cb=NMV2CommandBuffer encoder=NMV2RenderCommandEncoder pso=NMV2RenderPipelineState')
        expect('z14u commit 64x64 bgra8 vertices=3 before=0')
        expect('z12k method=21 queue=2 seq=1 ib=3 bytes=3980 accesses=2 snapshot=1')
        expect('z14 after=0 red=0 blue=0 bad=0 vertex_bad=0 guard_bad=0')
        expect('z14 staged=5 guards=59 detached=1')
        expect('gpu c19 submit=5 bg=0xff317091 previous=4')
        expect('z14 ib=995 draw=3 target=1001c4000 prior=4')
        expect('gpu c1 fence=5 actual=5 r=382 w=382 shadow=382 fault=0 intr=0 prot=0 fsr=0x400')
        expect('z14 retired=5 r=382 w=382')
        expect('gpu c17 detached=1 fault_mask=0x23 halt=0 ack=0x3 pinned=1')
        expect('z14 after=1 red=1152 blue=2944 bad=0 vertex_bad=0 guard_bad=0')
        expect('z14 ticket=5 fence=5 reset=1 drain=1 removed=1 branch=0 irq=0')
        expect('z14k draw_ok=1')
        expect('z12k reply=5 bytes=8')
        expect('z12k wait=5 timeout=0 retired=1')
        expect('z12k wait=5 timeout=1000000000 retired=1')
        expect('z14u status=4 error=0 rust_fence=5')
        expect(f'z14u red=1152 blue=2944 bad=0 vertex_bad=0 guard_bad=0 hash={image_hash}')
        tail=list(events)
        if [row for row in tail if row.startswith('z14u ')]!=['z14u released=1,1,1,1']:
            raise ValueError('texture or BO release')
        events=iter(row for row in tail if not row.startswith('z14u '))
        while bo:
            row=next(events,'')
            unmap=re.fullmatch(r'z10k unmap=([123]) lookups=2 hash=([0-9a-f]{8})',row)
            if not unmap or bo.pop(int(unmap[1]),None)!=unmap[2]:
                raise ValueError('BO digest or unmap mismatch: '+row)
            if not bo:
                expect('z10k tables_released=1 remaining=0')
            expect(f'z10k free={unmap[1]} auto=0 live={len(bo)} refs=1')
        if next(events,None) is not None:
            raise ValueError('extra events')
        report.update(verified=True,red=1152,blue=2944,bad=0,fence=5)
    except ValueError as exc:
        report['error']=str(exc)
    return report


def check(text):
    report=baseline(text,262144)
    draw=render(text)
    report.update(render_z14=draw,verified_z14=report['verified_z9'] and draw['verified'])
    return report


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
