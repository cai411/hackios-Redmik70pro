import unittest
from pathlib import Path
from manet_var53b4_log import check,BEGIN,STEPS

class DisabledBank(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=(Path(__file__).resolve().parents[1]/"dist/xnu-var53b3-fault-container-t51.log").read_text("utf8",errors="replace")

    def sample(self,mask):
        line=f"manet-gpu: b4 end changed={mask} accepted=3 reverted={mask} exact=1 ok=1 translation=0"
        return self.base.replace(STEPS[3],BEGIN+"\n"+line+"\n"+STEPS[3])

    def test_masks(self):
        for mask in range(4):
            ok,rows=check(self.sample(mask))
            self.assertTrue(ok)
            self.assertEqual(sum(" changed and restored" in s for s in rows),mask.bit_count())

    def test_incomplete(self):
        self.assertFalse(check(self.base)[0])
        for s in [BEGIN,"accepted=3","reverted=3","exact=1","translation=0",STEPS[3]]:
            self.assertFalse(check(self.sample(3).replace(s,"missing"))[0])

    def test_disagree(self):
        self.assertFalse(check(self.sample(3)+"\n"+self.sample(2))[0])
