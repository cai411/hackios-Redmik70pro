import unittest
from manet_var53b5f_log import check

TRACE="""manet-gpu: b5d tcm used=135 verified=8192 restored=135 checked=8192 ok=1 released=0
manet-gpu: b5f publish root=private leaves=138 asid=2 reset=1
manet-gpu: b5f roots match=1 control=0
manet-gpu: b5f enabled=1 sid=5 bank=2 synced=1 scm_begin=1
manet-gpu: b5f scm=0 answer=0
manet-gpu: b5f tcm=540 config=1 halt=0x8 ack=0x3
manet-gpu: b5f unhalt=1 ack=0 releasing=1
manet-gpu: b5f cm3_reset=0 init=0x100 ready=1 hfi_before=0
manet-gpu: b5f reset=1 hfi=1 ack=1 value=0x2f status=0x1
manet-gpu: b5f end phase=9 fw=1 hfi=1 ack=1 reset=1 drain=1 removed=1 hold=1
manet-gpu: b5f state ctrl=0 global=0 cb=0x400 irq=0 route=0x20000 halt=0x3 ack=0x3 cm3=0x1
panic(cpu 0): manet-gpu: b5f terminal return
"""

class BootEvidence(unittest.TestCase):
    def test_ring_evidence(self):
        s=TRACE.replace("manet-gpu: b5f reset=", "manet-gpu: b5h hfi_start ctrl=0 status=0x1\n"
            "manet-gpu: b5g live halt=0 ack=0x3 fw=0x100 hfi=0x1 cmd=4/4 msg=4/4\nmanet-gpu: b5f reset=")
        self.assertTrue(check(s)[1])
        for k in ("cmd=4/4","msg=4/4","fw=0x100","hfi_start"):
            self.assertFalse(check(s.replace(k,"missing"))[1])

    def test_early_hfi_does_not_prove_reply(self):
        s=TRACE.replace("hfi_before=0","hfi_before=0x1").replace("phase=9","phase=7")
        s=s.replace("hfi=1 ack=1","hfi=0 ack=0").replace("drain=1 removed=1","drain=0 removed=0")
        self.assertEqual(check(s)[:3],(True,False,False))

    def test_retained_ack(self):
        s=TRACE.replace("b5f unhalt=1 ack=0","b5g unhalt=1 ack=0x3")
        self.assertEqual(check(s)[:3],(True,True,True))
        self.assertEqual(check(s.replace("drain=1 removed=1","drain=0 removed=0"))[:3],(True,True,False))
        self.assertFalse(check(s.replace("unhalt=1 ack=0x3","unhalt=1 ack=0x2"))[0])

    def test_replay(self):
        self.assertEqual(check(TRACE*3)[:3],(True,True,True))
        for token in ("scm=0","init=0x100","cm3_reset=0","synced=1","ready=1","releasing=1"):
            self.assertEqual(check(TRACE.replace(token,"missing"))[:2],(False,False))
        for token in ("ack=1 value","status=0x1","phase=9","hfi=1"):
            self.assertEqual(check(TRACE.replace(token,"missing"))[:2],(True,False))
        for token in ("drain=1","removed=1","terminal return","irq=0","route=0x20000"):
            self.assertFalse(check(TRACE.replace(token,"missing"))[2])
