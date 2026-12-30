import unittest
from pathlib import Path
import manet_var53b5d_log as m

class ResetHeld(unittest.TestCase):
    def test_replay(self):
        p=Path(__file__).resolve().parents[1]/"dist/xnu-var53b5c-disabled-container-t51.log"
        if not p.exists():
            self.skipTest("needs b5c reference trace")
        raw=p.read_text("utf8","replace")
        initial=m.PREFIX+"initial cba2r=0 cbar=0 tcr2=0x4003c073 tcr=0x73bd73fd retained=0 asid2_hint=0 lease=0"
        self.assertFalse(m.check(raw)[0])
        for marker,rows in (("manet-gpu: b2 hfi_page=",[m.PACKET]),(m.STEPS[0],[initial]),(m.STEPS[3],[m.BEGIN,m.END])):
            raw=raw.replace(marker,"\n".join(rows+[marker]))
        self.assertTrue(m.check(raw)[0])
        for a,b in (("restored=135","restored=134"),("0x4003c073","0x38071"),("0x73bd73fd","0x80803520"),
                    ("posted=0","posted=1"),("doorbell=0","doorbell=1"),(m.BEGIN,""),(initial,""),
                    (m.END,m.END+"\n"+m.END),("retained=0 asid2","retained=1 asid2")):
            self.assertFalse(m.check(raw.replace(a,b,1))[0],a)
