import unittest
from manet_var53b5r_log import diagnose,classify,context_valid
def row(stage,raw=None):
    raw=[1]*10 if raw is None else raw
    v=sum(1<<i for i,x in enumerate(raw) if x!=0xffffffff)
    c=sum(1<<i for i,x in enumerate(raw) if x!=0xffffffff and x&1)
    return f"manet-gpu: b5r stage={stage} expected_reset={int(stage!=0)} observed=1 valid={v:#x} complete={c:#x} tcs="+",".join(hex(x) for x in raw)+"\n"
def case(*rows):
    return diagnose("".join(rows))[0]
class TCS(unittest.TestCase):
    def test_complete(self):
        r=row(0)+row(1)+row(2)
        self.assertIn("All sampled",classify(case(r,r)))
    def test_pre_pending(self):
        self.assertIn("before sleep",classify(case(row(0,[0]+[1]*9),row(1),row(2))))
    def test_post_pending(self):
        self.assertIn("after sleep",classify(case(row(0),row(1),row(2,[1]*9+[0]))))
    def test_invalid(self):
        a=case(row(0),row(1),row(2,[1]*9+[0xffffffff]))
        self.assertEqual(a[2][:2],(0x1ff,0x1ff))
        self.assertIn("Incomplete TCS evidence",classify(a))
    def test_wrong_mask(self):
        self.assertNotIn(0,case(row(0,[1]*9+[0xffffffff]).replace("complete=0x1ff","complete=0x3ff")))
    def test_skip_and_missing(self):
        skip="manet-gpu: b5r stage=1 expected_reset=1 observed=0\n"
        self.assertIsNone(case(row(0),skip,row(2))[1])
        self.assertIn("Incomplete TCS evidence",classify(case(row(0),skip,row(2))))
        self.assertIn("Incomplete TCS evidence",classify(case(row(0),row(2))))
    def test_conflict(self):
        self.assertNotIn(0,case(row(0),row(0,[0]+[1]*9)))
    def test_nonzero_other_bits(self):
        a=case(row(0,[0x100]*10))
        self.assertEqual(a[0][:2],(0x3ff,0))
    def test_bad_reset(self):
        self.assertNotIn(1,case(row(1).replace("expected_reset=1","expected_reset=0")))

def context_rows():
    p=lambda i:(f"manet-gpu: b5p stage={i} expected_reset={int(i!=0)} observed=1 valid=1 rpmh=0 gfx=0x3 cxbusy=0 cxbusy2=0 req=0 ack=0 rsc=0 rscbusy=0 pdc=0x80000001 cmd=228/228 msg=24/24\n")
    return ["manet-gpu: b5q ifpc=1 sched=1 core=1 cmd=228/228 msg=24/24 live_gx_off=1\n",
            p(0),row(0),"manet-gpu: b5f reset=1 hfi=1 ack=1\n",p(1),row(1),
            "manet-gpu: b5o first_n=2 first_last=0x1010006\n",p(2),row(2)]
class Context(unittest.TestCase):
    def ok(self,rows):
        t="".join(rows)
        return context_valid(t,diagnose(t)[0],(True,True,True))
    def test_repeated_mirrors(self):
        a=context_rows()
        self.assertTrue(self.ok(a*3))
    def test_reordered(self):
        a=context_rows()
        a[4],a[5]=a[5],a[4]
        self.assertFalse(self.ok(a))
    def test_missing(self):
        self.assertFalse(self.ok(context_rows()[:-1]))
    def test_bad_p_guard(self):
        a=context_rows()
        a[4]="manet-gpu: b5p stage=1 expected_reset=1 observed=0\n"
        self.assertFalse(self.ok(a))
    def test_bad_p_validity(self):
        a=context_rows()
        a[4]=a[4].replace("valid=1 rpmh=0","valid=0 rpmh=0xffffffff")
        self.assertFalse(self.ok(a))
    def test_duplicate_field(self):
        a=context_rows()
        a[2]=a[2].strip()+" complete=0x3ff\n"
        self.assertFalse(self.ok(a))
    def test_bad_checkpoint_order(self):
        a=context_rows()
        a[0],a[1]=a[1],a[0]
        self.assertFalse(self.ok(a))
    def test_duplicate_p_field(self):
        a=context_rows()
        a[4]=a[4].strip()+" valid=1\n"
        self.assertFalse(self.ok(a))
    def test_unknown_stage(self):
        a=context_rows()+[row(3)]
        self.assertFalse(self.ok(a))