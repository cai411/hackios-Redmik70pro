import unittest
from manet_var53b5q_log import features
prefix="manet-gpu: b5j power_ready=1\nmanet-gpu: b5i tables=2 cmd=216/216 msg=12/12 core=0\n"
acks=["manet-gpu: b5i reply id=11 head=0x1030b echo=0x40040b status=0",
      "manet-gpu: b5i reply id=11 head=0x1040b echo=0x50040b status=0",
      "manet-gpu: b5i reply id=14 head=0x1030e echo=0x60020e status=0"]
mark="manet-gpu: b5q ifpc=1 sched=1 core=1 cmd=228/228 msg=24/24 live_gx_off=1"
def make(events=acks,m=mark):return prefix+"\n".join(events)+"\n"+m+"\nmanet-gpu: b5f reset=1 "
class Features(unittest.TestCase):
    def test_pass(self):
        t=make();self.assertEqual(features(t+t),(True,True,True))
    def test_wrong_order(self):
        self.assertEqual(features(make([acks[1],acks[0],acks[2]])),(False,False,False))
    def test_conflicting(self):
        self.assertEqual(features(make([acks[0],acks[0].replace("status=0","status=1"),*acks[1:]])),(False,False,False))
    def test_no_ifpc_ack(self):
        self.assertEqual(features(make(acks[1:])),(False,False,False))
    def test_reject_ifpc(self):
        self.assertEqual(features(make([acks[0].replace("status=0","status=1")],mark.replace("ifpc=1 sched=1 core=1","ifpc=0 sched=0 core=0"))),(False,False,False))
    def test_hwsched_failure(self):
        self.assertEqual(features(make([acks[0],acks[1].replace("status=0","status=1")],mark.replace("sched=1 core=1","sched=0 core=0"))),(True,False,False))
    def test_core_missing(self):
        self.assertEqual(features(make(acks[:2])),(True,True,False))
    def test_bad_index_or_guard(self):
        self.assertEqual(features(make(m=mark.replace("228/228","224/224"))),(True,True,False))
        self.assertEqual(features(make(m=mark.replace("live_gx_off=1","live_gx_off=0"))),(True,True,False))
