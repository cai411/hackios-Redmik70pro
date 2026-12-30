import unittest
from manet_var53b5l_log import check

class Rollback(unittest.TestCase):
    def test_partial(self):
        lines=[f"phase=0 i={i} off={i*4} old=0x82204514 cur=0x82204514 goal=0" for i in range(16)]
        lines+=["phase=0 diff=0 gate=0 busy=0 pdc=0x101",
                "phase=1 diff=0 gate=0x1000000 busy=0 pdc=0x101",
                "stop=2 old=0x82204514 got=0x82204514 target=0",
                "phase=2 diff=1 gate=0x1000000 busy=0 pdc=0x101",
                "phase=3 diff=0 gate=0 busy=0 pdc=0x101","rollback=1"]
        trace="\n".join("manet-gpu: b5l "+row for row in lines)+"\n"
        self.assertEqual(check(trace*2)[:2],(False,True))
        for k in ("phase=3 diff=0","phase=1 diff=0","rollback=1","got=0x82204514","i=15"):
            self.assertFalse(check(trace.replace(k,k.split('=')[0]+"=55"))[1],k)
