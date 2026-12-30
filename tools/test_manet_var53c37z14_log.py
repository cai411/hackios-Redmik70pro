import unittest
from manet_var53c37z14_log import render, reference

TRACE = """manet-z10k: alloc=1 bytes=131072 span=131072
manet-z10k: stage=1 va=1001e0000 pages=32 published=0
manet-z10k: alloc=2 bytes=131072 span=131072
manet-z10k: stage=2 va=1001c0000 pages=32 published=0
manet-z10k: alloc=3 bytes=131072 span=131072
manet-z10k: stage=3 va=1001a0000 pages=32 published=0
manet-z14u: va=1001e0000,1001c0000,1001a0000
manet-z14u: cb=NMV2CommandBuffer encoder=NMV2RenderCommandEncoder pso=NMV2RenderPipelineState
manet-z14u: commit 64x64 bgra8 vertices=3 before=0
manet-z12k: method=21 queue=2 seq=1 ib=3 bytes=3980 accesses=2 snapshot=1
manet-z14: after=0 red=0 blue=0 bad=0 vertex_bad=0 guard_bad=0
manet-z14: staged=5 guards=59 detached=1
manet-gpu: c19 submit=5 bg=0xff317091 previous=4
manet-z14: ib=995 draw=3 target=1001c4000 prior=4
manet-gpu: c1 fence=5 actual=5 r=382 w=382 shadow=382 fault=0 intr=0 prot=0 fsr=0x400
manet-z14: retired=5 r=382 w=382
manet-gpu: c17 detached=1 fault_mask=0x23 halt=0 ack=0x3 pinned=1
manet-z14: after=1 red=1152 blue=2944 bad=0 vertex_bad=0 guard_bad=0
manet-z14: ticket=5 fence=5 reset=1 drain=1 removed=1 branch=0 irq=0
manet-z14k: draw_ok=1
manet-z12k: reply=5 bytes=8
manet-z12k: wait=5 timeout=0 retired=1
manet-z12k: wait=5 timeout=1000000000 retired=1
manet-z14u: status=4 error=0 rust_fence=5
manet-z14u: red=1152 blue=2944 bad=0 vertex_bad=0 guard_bad=0 hash=b0fe3645
manet-z14u: released=1,1,1,1
manet-z10k: unmap=3 lookups=2 hash=9b0d2fde
manet-z10k: free=3 auto=0 live=2 refs=1
manet-z10k: unmap=1 lookups=2 hash=6ee6c141
manet-z10k: free=1 auto=0 live=1 refs=1
manet-z10k: unmap=2 lookups=2 hash=9b72e645
manet-z10k: tables_released=1 remaining=0
manet-z10k: free=2 auto=0 live=0 refs=1
"""


class Triangle(unittest.TestCase):
    def test_evidence(self):
        self.assertEqual(reference()[0], 'b0fe3645')
        self.assertTrue(render(TRACE)['verified'])
        self.assertFalse(render(TRACE+TRACE)['verified'])
        for line in TRACE.splitlines():
            self.assertFalse(render(TRACE.replace(line+'\n',''))['verified'],line)

    def test_damage(self):
        for field in ('bad=0','red=1152','blue=2944','rust_fence=5','b0fe3645','9b72e645',
                      'guard_bad=0','actual=5','draw=3','live=0','drain=1','status=4'):
            self.assertFalse(render(TRACE.replace(field,field+'1'))['verified'],field)
