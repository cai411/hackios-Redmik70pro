import unittest
from manet_z55_timing import correlate
class Timeline(unittest.TestCase):
    line='manet-z55: job=1 g=2 w=256 h=128 prep=100 queue=120 start=135 us=55'
    def run_case(self,line):
        return correlate(line,dict(sent=1,worst=55),dict(phases={8:dict(held=dict(start_us=110),next_update_us=35)}))
    def test_clipped_overlap(self):
        d=self.run_case(self.line)
        self.assertFalse(d['errors'])
        self.assertEqual(d['phases']['8'],dict(jobs=[1],prepare_us=10,queue_us=15,ioctl_us=10,first_us=35))
    def test_sync(self):
        self.assertEqual(self.run_case(self.line.replace('queue=120','queue=0'))['phases']['8']['queue_us'],0)
    def test_invalid(self):
        for line in ('',self.line*2,self.line.replace('120','150'),self.line.replace('us=55','us=54')):
            self.assertTrue(self.run_case(line)['errors'])
