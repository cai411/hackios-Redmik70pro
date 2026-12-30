from pathlib import Path
import unittest
from manet_var53b5i_log import check

class TableEvidence(unittest.TestCase):
    def test_synthetic(self):
        path=Path(__file__).resolve().parents[1]/'dist/xnu-var53b5h-hfi-container-t51.log'
        if not path.exists():self.skipTest("needs local h trace")
        raw=path.read_text('utf8','replace')
        self.assertEqual(check(raw)[:3],(False,False,False))
        s=raw.replace("manet-gpu: b5f reset=1 ","""manet-gpu: b5i version=0x20060001 valid=1
manet-gpu: b5i reply id=15 head=0x1030f echo=0x20340f status=0
manet-gpu: b5i reply id=3 head=0x10403 echo=0x30a003 status=0
manet-gpu: b5i tables=2 cmd=216/216 msg=12/12 core=0
manet-gpu: b5f reset=1 """)
        self.assertEqual(check(s)[:3],(True,True,False))
        s=s.replace("manet-gpu: b5f end phase","""manet-gpu: b5i baseline=0x3 client=0x1
manet-gpu: b5i arbiter=0x2 transition=1
manet-gpu: b5i fresh=1 final=2
manet-gpu: b5f end phase""").replace("drain=0 removed=0","drain=1 removed=1").replace("state ctrl=0x27","state ctrl=0").replace("route=0x2 halt=0 ack=0x3","route=0x20000 halt=0x2 ack=0x2")
        self.assertEqual(check(s)[:3],(True,True,True))
        for token in ("0x20340f","0x30a003","216/216","12/12","0x10403","valid=1\nmanet-gpu: b5i"):
            self.assertFalse(check(s.replace(token,"bad"))[1],token)
        for token in ("fresh=1","removed=1","transition=1","client=0x1"):
            self.assertFalse(check(s.replace(token,"bad"))[2],token)
