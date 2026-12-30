import unittest
from manet_var53b5n_log import diagnose
def row(**changes):
    v=dict(sleep=1,first_ok=1,first_n=1,first_last=0x1010006,busy_checked=1,busy_ok=1,
        busy_n=1,busy_last=0,guard=1,clear_sent=1,final_status=0x1010006,ok=1)
    v.update(changes)
    return "manet-gpu: b5n "+" ".join(f"{k}={val:#x}" for k,val in v.items())+"\n"
class SleepDiagnostic(unittest.TestCase):
    def test_pass(self):
        self.assertEqual(diagnose(row()*2)[0],[(True,"handshake passed")])
    def test_status_timeout(self):
        self.assertEqual(diagnose(row(first_ok=0,first_n=1000,first_last=6,busy_checked=0,
            busy_ok=0,busy_n=0,busy_last=0xffffffff,ok=0))[0],[(True,"status/ACK poll timeout")])
    def test_busy_timeout(self):
        self.assertEqual(diagnose(row(busy_n=1000,busy_ok=0,busy_last=1,ok=0))[0],[(True,"BUSY poll timeout")])
    def test_bad_read(self):
        self.assertEqual(diagnose(row(first_ok=0,first_last=0xffffffff,busy_checked=0,busy_n=0,
            busy_ok=0,busy_last=0xffffffff,ok=0))[0],[(True,"status/ACK invalid read")])
    def test_guard(self):
        self.assertEqual(diagnose(row(guard=0,clear_sent=0,final_status=0xffffffff,ok=0))[0],
            [(True,"post-poll clock/reset guard failed")])
    def test_inconsistent(self):
        self.assertEqual(diagnose(row(busy_ok=0,busy_last=0))[0],[])
