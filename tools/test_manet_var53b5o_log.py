import unittest
from manet_var53b5o_log import diagnose
def row(**changes):
    v=dict(first_n=2,first_last=0x1010006,phase=4,req_before=1,busy_before=1,
        clear_sent=1,req_after=0,busy_ok=1,busy_n=2,busy_last=0,final_status=0x1010006,ok=1)
    v.update(changes)
    return "manet-gpu: b5o "+" ".join(f"{k}={val:#x}" for k,val in v.items())+"\n"
class ClearBeforeBusy(unittest.TestCase):
    def test_pass(self):
        self.assertEqual(diagnose(row()*2)[0],[(True,"sleep handshake passed; BUSY released after clear")])
    def test_stuck(self):
        self.assertEqual(diagnose(row(busy_ok=0,busy_n=1000,busy_last=1,ok=0))[0],
            [(False,"BUSY timeout after release")])
    def test_req_stuck(self):
        self.assertEqual(diagnose(row(phase=2,req_after=1,busy_ok=0,busy_n=0,busy_last=0xffffffff,
            final_status=0xffffffff,ok=0))[0],[(False,"request clear not verified or post-clear guard stopped")])
    def test_state_lost(self):
        self.assertEqual(diagnose(row(final_status=6,ok=0))[0],[(False,"post-BUSY state check failed")])
    def test_auto_clear(self):
        self.assertEqual(diagnose(row(req_before=0,clear_sent=0,busy_before=0))[0],[(True,"sleep handshake passed")])
    def test_inconsistent(self):
        self.assertEqual(diagnose(row(busy_last=1))[0],[])
