"""Replay a local b4 log with simulated b5b events, never a device result."""
from pathlib import Path
import unittest
import manet_var53b5b_log as probe

DIST=Path(__file__).resolve().parents[1]/"dist"

class ProbeLog(unittest.TestCase):
    def test_replay(self):
        base=DIST/"xnu-var53b4-fields-container-t51.log"
        if not base.exists():
            self.skipTest("requires local b4 log")
        text=base.read_text("utf8","replace")
        group=probe.expected("0x60","0x1234")
        def parse(rows):
            end=probe.STEPS[3]
            return probe.check(text.replace(end,"\n".join(rows+[end])))[0]
        self.assertTrue(parse(group))
        for i,row in enumerate(group):
            self.assertFalse(parse(group[:i]+group[i+1:]))
            self.assertFalse(parse(group[:i]+[row+"!"]+group[i+1:]))
        self.assertFalse(parse([r.replace("tcr=0x1234","tcr=0x1235") if "read=1 " in r else r for r in group]))
        self.assertFalse(parse([r.replace("global=0 ","global=0x400 ") for r in group]))
        self.assertFalse(parse(group[:-2]+[group[-1],group[-2]]))

    def test_panic(self):
        log=DIST/"xnu-var53b5a-format-container-t51.log"
        if not log.exists():
            self.skipTest("requires local b5a log")
        self.assertFalse(probe.check(log.read_text("utf8","replace"))[0])

if __name__=="__main__":
    unittest.main()
