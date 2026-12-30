import unittest
from manet_var53c37i_log import check
class Clients(unittest.TestCase):
    def test_masks(self):
        x="timing37 main_us=750000 gate_us=801000\nreg37 pid=69 n=1 type=3 list=-1 page=-1 usage=-1 props=0 errno=0 us=22 made=0 open=0 age=5000 queue=1\n"
        p="client37 n=1 round=0 pre=0 post=7 pre_us=12 post_us=13 client_us=14 span_us=16 early=1 resets=2\n"
        r=check(x+p+x+p)
        self.assertTrue(r['probe_complete'])
        self.assertFalse(r['reg_complete'])
        for a,b in [('n=1','n=2'),('post=7','post=8'),('early=1','early=3'),('round=0','round=36')]:
            self.assertFalse(check(x+p.replace(a,b))['probe_complete'])
        self.assertFalse(check(x)['probe_complete'])
