import unittest
from manet_var53c37z11_log import copy_evidence,expected_digest
from test_manet_var53c37z10_log import TRACE as OLD

TRACE="""manet-z10: a=1 b=1 cpu=1 va=1001e0000,1001c0000
manet-z10: words=65536 dirty=0 bad=0 hash=e59e1dc5,219e1dc5
manet-z11: after=0 src_bad=0 dst_bad=0 guard_bad=0
manet-z11: staged=48 guards=16 detached=1
manet-gpu: c19 submit=5 bg=0xff317091 previous=4
manet-gpu: c18 cb=0 sync=1
manet-gpu: c18 cb=2 sync=1
manet-gpu: c18 rebound=1 reset=1 gx_off=1
manet-z11: kick=24 words=24576 src=1001e4000 dst=1001c4000 prior=4
manet-gpu: c1 fence=5 actual=5 r=382 w=382 shadow=382 fault=0 intr=0 prot=0 fsr=0x400
manet-z11: retired=5 r=382 w=382
manet-gpu: c14 idle=8 r=1415 w=1415 shadow=1415 final=69 draw=68 status=0x1
manet-gpu: c17 cb=0 sync=1 status=0
manet-gpu: c17 cb=2 sync=1 status=0
manet-gpu: c17 detached=1 fault_mask=0x23 halt=0 ack=0x3 pinned=1
manet-z11: after=1 src_bad=0 dst_bad=0 guard_bad=0
manet-z11: ticket=5 fence=5 reset=1 drain=1 removed=1 branch=0 irq=0
manet-z11k: fixed_copy=1
manet-z11u: rc=0 close=0 src_bad=0 dst_bad=0 guard_bad=0 hash=a19e1dc5
manet-z10: objects_released=1,1
manet-z10k: tables_released=1 remaining=0
manet-z9: freed_device=1 freed_queue=1
"""


class Transfer(unittest.TestCase):
    def test_fixed_copy(self):
        self.assertEqual(expected_digest(),'a19e1dc5')
        self.assertTrue(copy_evidence(TRACE)['verified'])
        self.assertTrue(copy_evidence(TRACE.replace('prior=4\n','prior=4\\n').replace(
            'retired=5 r=382 w=382\n','retired=5 r=382 w=382\\n'))['verified'])
        self.assertFalse(copy_evidence(OLD)['verified'])

    def test_damage(self):
        for row in TRACE.splitlines():
            self.assertFalse(copy_evidence(TRACE.replace(row,''))['verified'],row)
        for old,new in [('actual=5','actual=4'),('fault=0','fault=1'),('guard_bad=0','guard_bad=1'),
                        ('a19e1dc5','219e1dc5'),('drain=1','drain=0'),('sync=1','sync=0'),
                        ('branch=0','branch=1'),('irq=0','irq=01')]:
            self.assertFalse(copy_evidence(TRACE.replace(old,new))['verified'],old)

    def test_order(self):
        self.assertFalse(copy_evidence(TRACE+TRACE)['verified'])
        self.assertFalse(copy_evidence('\n'.join(reversed(TRACE.splitlines())))['verified'])
        self.assertFalse(copy_evidence('[ 55.0]: '+TRACE)['verified'])
