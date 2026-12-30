import unittest

from manet_var53c37z15_log import reference, render


BEGIN = """manet-z10k: alloc=1 bytes=131072 span=131072
manet-z10k: stage=1 va=1001e0000 pages=32 published=0
manet-z10k: alloc=2 bytes=131072 span=131072
manet-z10k: stage=2 va=1001c0000 pages=32 published=0
manet-z10k: alloc=3 bytes=131072 span=131072
manet-z10k: stage=3 va=1001a0000 pages=32 published=0
manet-z15u: va=1001e0000,1001c0000,1001a0000
"""
PASS = """manet-z15u: cb=NMV2CommandBuffer encoder=NMV2RenderCommandEncoder pso=NMV2RenderPipelineState
manet-z15u: commit frame={n} 64x64 bgra8 vertices=3 before={prev}
manet-z15k: method=21 queue=2 seq={n} ib=3 bytes=3980 accesses=2 snapshot=1
manet-z15: image={prior} red={old_red} blue={old_blue} bad=0 vertex_bad=0 guard_bad=0
manet-z15: staged=5 guards=59 detached=1
manet-gpu: c19 submit={stamp} bg=0xff317091 previous={last}
manet-z15: framed=72 bv_before=0 sram=0
manet-z15: ib=995 draw=3 target=1001c4000 prior=4
manet-gpu: c1 fence=5 actual=5 r=382 w=382 shadow=382 fault=0 intr=0 prot=0 fsr=0x400
manet-z15: br=382 ib=0x61044000 rem=0 roq=0 bv=382 ib=0x61044000 rem=0 roq=0 sram=0x1 bv_fence={stamp}
manet-z15: retired={stamp} r=382 w=382
manet-gpu: c17 detached=1 fault_mask=0x23 halt=0 ack=0x3 pinned=1
manet-z15: image={n} red={red} blue={blue} bad=0 vertex_bad=0 guard_bad=0
manet-z15: ticket={stamp} fence={stamp} reset=1 drain=1 removed=1 branch=0 irq=0
manet-z15k: draw_ok=1
manet-z12k: reply={stamp} bytes=8
manet-z12k: wait={stamp} timeout=0 retired=1
manet-z12k: wait={stamp} timeout=1000000000 retired=1
manet-z15u: status=4 error=0 rust_fence={stamp}
manet-z15u: red={red} blue={blue} bad=0 vertex_bad=0 guard_bad=0 hash={checksum}
manet-z15u: retired={n} same_buffers=1
"""
FIRST = PASS.format(n=1, prev=0, prior=0, old_red=0, old_blue=0, stamp=5,
                    last=4, red=1152, blue=2944, checksum='b0fe3645')
SECOND = PASS.format(n=2, prev=5, prior=1, old_red=1152, old_blue=2944, stamp=6,
                     last=5, red=2944, blue=1152, checksum='81af67c5')
END = """manet-z15u: released=1,1,1,1
manet-z10k: unmap=2 lookups=2 hash=e62897c5
manet-z10k: free=2 auto=0 live=2 refs=1
manet-z10k: unmap=1 lookups=2 hash=6ee6c141
manet-z10k: free=1 auto=0 live=1 refs=1
manet-z10k: unmap=3 lookups=2 hash=c8e58b53
manet-z10k: tables_released=1 remaining=0
manet-z10k: free=3 auto=0 live=0 refs=1
"""
TRACE = BEGIN + FIRST + SECOND + END


class Pair(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(reference(), (['b0fe3645', '81af67c5'],
                                       {1: '6ee6c141', 2: 'e62897c5', 3: 'c8e58b53'}))
        pair = render(TRACE)
        self.assertTrue(pair['verified'], pair.get('error'))
        self.assertEqual([row['fence'] for row in pair['frames']], [5, 6])

    def test_required_events(self):
        for i, row in enumerate(TRACE.splitlines(keepends=True)):
            lines = TRACE.splitlines(keepends=True)
            lines.pop(i)
            self.assertFalse(render(''.join(lines))['verified'], row)
        for pair in (FIRST, SECOND, FIRST + FIRST, SECOND + FIRST, FIRST + SECOND + SECOND):
            self.assertFalse(render(BEGIN + pair + END)['verified'])

    def test_reuse(self):
        for old, new in (('bv_fence=6', 'bv_fence=5'), ('rust_fence=6', 'rust_fence=5'),
                         ('before=5', 'before=0'), ('same_buffers=1', 'same_buffers=0'),
                         ('81af67c5', 'b0fe3645'), ('red=2944', 'red=1152'),
                         ('image=1', 'image=0'), ('rem=0', 'rem=33'), ('drain=1', 'drain=0')):
            bad = SECOND.replace(old, new)
            self.assertNotEqual(bad, SECOND)
            self.assertFalse(render(BEGIN + FIRST + bad + END)['verified'], old)
        self.assertFalse(render(TRACE.replace('c8e58b53', '9b0d2fde'))['verified'])
        self.assertFalse(render(TRACE.replace('e62897c5', '9b72e645'))['verified'])

    def test_replayed_kernel_tail(self):
        self.assertTrue(render(TRACE + '[ 2.3]: manet-z15: retired=6 r=382 w=382\n')['verified'])
        self.assertFalse(render(TRACE + '[ 2.3]: manet-z15: retired=4 r=382 w=382\n')['verified'])
