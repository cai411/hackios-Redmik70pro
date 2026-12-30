import unittest
from pathlib import Path
from manet_var53b5j_log import check

class Core(unittest.TestCase):
    def test_synthetic(self):
        p=Path(__file__).resolve().parents[1]/"dist/xnu-var53b5i-tables-container-t51.log"
        if not p.exists():self.skipTest("requires b5i trace")
        s=p.read_text('utf8','replace')
        self.assertEqual(check(s)[:4],(False,False,False,False))
        s=s.replace("manet-gpu: b5f tcm=","manet-gpu: b5j power_ready=1\nmanet-gpu: b5f tcm=")
        s=s.replace("manet-gpu: b5f reset=1 ","""manet-gpu: b5i reply id=11 head=0x31030b echo=0x40040b status=0
manet-gpu: b5i reply id=14 head=0x41030e echo=0x50020e status=0
manet-gpu: b5j sched=1 core=1 cmd=224/224 msg=20/20 gx_off=1
manet-gpu: b5f reset=1 """)
        s=s.replace("manet-gpu: b5i baseline=","""manet-gpu: b5j sleep=1 status=0x1010000 done=1
manet-gpu: b5j power_restore=1 gx_off=1
manet-gpu: b5i baseline=""")
        self.assertEqual(check(s)[:4],(True,True,True,False))
        for t in ("0x40040b","0x50020e","224/224","20/20","0x41030e","sched=1","gx_off=1"):
            self.assertFalse(check(s.replace(t,'bad'))[1])
        self.assertFalse(check(s.replace("0x1010000","0x1000000"))[2])
        s=s.replace("manet-gpu: b5j power_ready=1","manet-gpu: b5j initial=0 busy=0 pdc=0x101 start=0\nmanet-gpu: b5k enabled=0x80000101 gate=0\nmanet-gpu: b5j power_ready=1")
        self.assertFalse(check(s)[2])
        s=s.replace("manet-gpu: b5j power_restore=1","manet-gpu: b5k restored=0x101 gate=0\nmanet-gpu: b5j power_restore=1")
        self.assertTrue(check(s)[2])
        self.assertFalse(check(s.replace("restored=0x101","restored=0x1"))[2])
