import unittest
from manet_var53c37h_log import check
class Timing(unittest.TestCase):
    def test_snapshot(self):
        x="timing37 main_us=750000 gate_us=801000\nreg37 pid=69 n=1 type=3 list=-1 page=-1 usage=-1 props=0 errno=0 us=22 made=0 open=0 age=5000 queue=1\n"
        p="port37 n=1 before=0,0,-1,0,0 scheduled=0,1,0,4,0 after=0,1,0,5,1 client_us=111 span_us=222\n"
        r=check(x+p+x+p)
        self.assertTrue(r['probe_complete'])
        self.assertEqual(r['ports'][0]['after'],(0,1,0,5,1))
        self.assertFalse(r['reg_complete'])
        self.assertFalse(check(x)['probe_complete'])
        self.assertFalse(check(x+p.replace('n=1','n=2'))['probe_complete'])
