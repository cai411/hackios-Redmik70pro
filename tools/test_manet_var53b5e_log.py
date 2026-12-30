import unittest
from pathlib import Path
import manet_var53b5e_log as m

class DisabledRoot(unittest.TestCase):
    def test_replay(self):
        p=Path(__file__).resolve().parents[1]/"dist/xnu-var53b5d-tcm-container-t51.log"
        if not p.exists():
            self.skipTest("needs b5d reference trace")
        raw=p.read_text("utf8","replace")
        def result(events):
            return m.check(raw.replace(m.END,"\n".join([m.END,*events])))[0]
        self.assertTrue(result(m.EVENTS))
        self.assertFalse(result([]))
        self.assertFalse(result(m.EVENTS[::-1]))
        self.assertFalse(result(m.EVENTS+["manet-gpu: b5e hold=1 pinned=1 revoke_unverified=1"]))
        for i in range(3):
            self.assertFalse(result(m.EVENTS[:i]+m.EVENTS[i+1:]))
            self.assertFalse(result(m.EVENTS[:i]+[m.EVENTS[i]+"!"]+m.EVENTS[i+1:]))
        self.assertFalse(result(m.EVENTS*2))
