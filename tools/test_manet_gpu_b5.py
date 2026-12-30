import unittest
from pathlib import Path
from manet_var53b5_log import check,STEPS

class FormatTrial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=(Path(__file__).resolve().parents[1]/"dist/xnu-var53b4-fields-container-t51.log").read_text("utf8",errors="replace")
        steps="""begin reset=1 blocked=1 disabled=1
step=0 delta=0x1 target=0x1 maskdiff=0
step=1 delta=0x2 target=0x1f300 maskdiff=0
step=2 delta=0x4 target=0x38011 maskdiff=0x60
step=3 delta=0x8 target=0x80803520 maskdiff=0
end changed=15 accepted=15 restored=15 views=0 exact=1 ok=1 translation=0"""
        cls.sample=cls.base.replace(STEPS[3],''.join('manet-gpu: b5 '+s+'\n' for s in steps.splitlines())+STEPS[3])

    def test_good(self):
        self.assertTrue(check(self.sample)[0])
        self.assertTrue(check(self.sample.replace('delta=0x1 ','delta=0x11 ').replace('views=0 ','views=0x10 '))[0])
    def test_reject(self):
        self.assertFalse(check(self.base)[0])
        for s in ('maskdiff=0x60','step=3','accepted=15','restored=15','views=0 ','exact=1','disabled=1'):
            self.assertFalse(check(self.sample.replace(s,'invalid'))[0])
