import unittest
from manet_var53b5y_log import staging

class Private(unittest.TestCase):
    sample="""manet-gpu: b5u start=1 alloc=4 next=0x60052000
manet-gpu: b5y private=1 cb0=0 fsr=0x400 sid0_blocked=1 published=0
manet-gpu: b5y leaves=41 shared=10 sqe=85296 aqe=33172 scratch=1 plan=0x61000000,0x61020000
manet-gpu: b5w request=1 before=0x3
manet-gpu: b5y cp_base=0,0 aqe0=0,0 wrote=0 guard=1
manet-gpu: b5x status=0x1
"""
    def test_valid(self):
        self.assertEqual(staging(self.sample*2),(True,True))
    def test_z(self):
        s=self.sample.replace('cb0=0','cb0=0x3ffde71e')
        self.assertEqual(staging(s),(False,False))
        s=s.replace('manet-gpu: b5y private','manet-gpu: b5z built=1 stable=1 enabled=0\nmanet-gpu: b5y private')
        self.assertEqual(staging(s),(True,True))
        for a,b in [('71e','71f'),('stable=1','stable=0'),('enabled=0','enabled=1'),('built=1','built=0')]:
            self.assertEqual(staging(s.replace(a,b)),(False,False))
    def test_bad_table(self):
        for a,b in [('fsr=0x400','fsr=0x402'),('cb0=0','cb0=1'),('85296','85360'),('published=0','published=1')]:
            self.assertEqual(staging(self.sample.replace(a,b)),(False,False))
    def test_bad_read(self):
        for a,b in [('guard=1','guard=0'),('aqe0=0','aqe0=0xffffffff'),('wrote=0','wrote=1')]:
            self.assertEqual(staging(self.sample.replace(a,b)),(True,False))
