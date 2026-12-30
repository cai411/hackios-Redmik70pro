import unittest
from manet_var53b5t_log import assess
from test_manet_var53b5s_log import full
MARK="manet-gpu: b5t partial=1 first_boot_done=0 skipped_rsc_sleep=1 reason=first_boot_incomplete attempted=1 core_ok=1 guard=1 reset=1 hold=1\n"
END="manet-gpu: b5f end phase=9 fw=1 hfi=1 ack=1 reset=1 drain=0 removed=0 hold=1\nmanet-gpu: b5f state ctrl=0x27 global=0 cb=0x400 irq=0 route=0x2 halt=0 ack=0x3 cm3=0x1\nmanet-gpu: b5f terminal return; retain clocks, queue alias and pool until reboot\n"
def good():
    rows=full()
    i=next(i for i,x in enumerate(rows) if "b5o first_n" in x)
    t="".join(rows[:i]).replace("b5f reset=1 hfi=1 ack=1\n","b5f reset=1 hfi=1 ack=1 value=0x1 status=0x1\n")
    return t+MARK+END
class Partial(unittest.TestCase):
    def test_good(self):
        t=good();self.assertEqual(assess(t*3,(True,True,True))[:2],(True,True))
    def test_negative_ack(self):
        t=good().replace("core_ok=1","core_ok=0").replace("b5q ifpc=1 sched=1 core=1","b5q ifpc=1 sched=0 core=0")
        self.assertEqual(assess(t,(True,False,False))[:2],(True,False))
    def test_conflict(self):
        self.assertFalse(assess(good()+MARK.replace("guard=1","guard=0"),(True,True,True))[0])
    def test_sleep_present(self):
        self.assertFalse(assess(good()+"manet-gpu: b5j sleep=1 status=0x1010006 done=0\n",(True,True,True))[0])
    def test_stage2(self):
        self.assertFalse(assess(good()+"manet-gpu: b5p stage=2 expected_reset=1 observed=0\n",(True,True,True))[0])
    def test_removed(self):
        self.assertFalse(assess(good().replace("removed=0","removed=1"),(True,True,True))[0])
    def test_guard(self):
        self.assertFalse(assess(good().replace("guard=1","guard=0"),(True,True,True))[0])
    def test_bad_context(self):
        self.assertFalse(assess(good().replace("route=0x2","route=0x20000"),(True,True,True))[0])
    def test_no_terminal(self):
        self.assertFalse(assess(good().replace("manet-gpu: b5f terminal return","missing"),(True,True,True))[0])
    def test_order(self):
        t=good().replace(MARK,"")
        self.assertFalse(assess(MARK+t,(True,True,True))[0])
    def test_no_first_boot_false(self):
        self.assertFalse(assess(good().replace("first_boot_done=0","first_boot_done=1"),(True,True,True))[0])
    def test_features_mismatch(self):
        self.assertFalse(assess(good(),(True,True,False))[0])

    def test_stage1_busy(self):
        t=good().replace("rscbusy=0 pdc=","rscbusy=1 pdc=")
        self.assertFalse(assess(t,(True,True,True))[0])
    def test_stage1_sleep_status(self):
        t=good().replace("rsc=0 rscbusy=0","rsc=0x10000 rscbusy=0")
        self.assertFalse(assess(t,(True,True,True))[0])
    def test_stage1_req(self):
        t=good().replace("req=0 ack=0","req=1 ack=0")
        self.assertFalse(assess(t,(True,True,True))[0])
    def test_mirrored_panic_suffix(self):
        t=good()
        a=t.replace("until reboot","until reboot @manet-var53b5f-run.h:186 ==")
        b=t.replace("until reboot","until reboot @manet-var53b5f-run.h:186")
        self.assertTrue(assess(a+b,(True,True,True))[0])
    def test_actual_s_mirror_as_synthetic_skip(self):
        from pathlib import Path
        import re
        p=Path(__file__).resolve().parents[1]/"dist/xnu-var53b5s-rscdiag-container-t51.log"
        if not p.exists():self.skipTest("requires prior s log")
        t=p.read_text("utf8",errors="replace")
        t="\n".join(x for x in t.splitlines() if not re.search(r"manet-gpu: (?:b5[prs] stage=2|b5o |b5j sleep=1)",x))
        t=t.replace("manet-gpu: b5f end ",MARK+"manet-gpu: b5f end ")
        self.assertTrue(assess(t,(True,True,True))[0])