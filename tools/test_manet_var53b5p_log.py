import unittest
from manet_var53b5p_log import diagnose
def row(**changes):
    v=dict(stage=0,expected_reset=0,observed=1,valid=1,rpmh=0,gfx=1,cxbusy=0x40000000,
        cxbusy2=0,req=0,ack=0,rsc=0,rscbusy=0,pdc=0x80000001,cmd="224/224",msg="20/20")
    v.update(changes)
    return "manet-gpu: b5p "+" ".join(f"{k}={val:#x}" if isinstance(val,int) else f"{k}={val}" for k,val in v.items())+"\n"
class Snapshot(unittest.TestCase):
    def test_active_busy(self):
        self.assertIn("RPMh=ACTIVE CX bit30=1",diagnose(row())[0][0])
    def test_slumber(self):
        self.assertIn("RPMh=SLUMBER CX bit30=0",diagnose(row(stage=2,expected_reset=1,rpmh=15,cxbusy=0))[0][2])
    def test_invalid(self):
        self.assertIn("invalid MMIO",diagnose(row(valid=0,cxbusy=0xffffffff))[0][0])
    def test_guard(self):
        self.assertEqual(diagnose("manet-gpu: b5p stage=1 expected_reset=1 observed=0\n")[0],
            {1:"observation skipped by guard"})
    def test_duplicate(self):
        self.assertIn(0,diagnose(row()*2)[0])
        self.assertNotIn(0,diagnose(row()+row(rpmh=3))[0])
    def test_bad_reset(self):
        self.assertEqual(diagnose(row(expected_reset=1))[0],{})
