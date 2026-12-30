from pathlib import Path
import unittest
import manet_var53b5c_log as p

class Retained(unittest.TestCase):
    def test_trace(self):
        base=Path(__file__).resolve().parents[1]/"dist/xnu-var53b4-fields-container-t51.log"
        if not base.exists():
            self.skipTest("needs b4 reference trace")
        text=base.read_text("utf8","replace")
        def check(group):
            return p.check(text.replace(p.STEPS[3],"\n".join(group+[p.STEPS[3]])))[0]
        for diff in ("0","0x20","0x40","0x60"):
            self.assertTrue(check(p.expected(diff)))
        self.assertFalse(check(p.expected("0x80")))
        group=p.expected("0x60")
        for i in range(len(group)):
            self.assertFalse(check(group[:i]+group[i+1:]))
        self.assertFalse(check(group[::-1]))
        self.assertFalse(check(group+["manet-gpu: b5c error"]))
        self.assertFalse(check([s.replace("exact_restore=0","exact_restore=1") for s in group]))
