import unittest
from manet_var53c30_log import wide

class Wide(unittest.TestCase):
    def test_phase(self):
        for g in range(32):
            for y in range(1,99):
                v=((2*y+1)*56-100)*128//100
                self.assertEqual(v,((2*(100*g+y)+1)*1792-3200)*128//3200-56*g*256)
                self.assertLess(v//256+1,56)
    def test_trace(self):
        s="""manet-gpu: c30 b=0 frame=0 sid=0 group=0 fence=0x2900 pos=457 guard=0 bad=9 seam=2 max=2 varied=10 valid=98
manet-gpu: c30 ns=0 stage=1 gpu=2 check=5 age=0
manet-gpu: c30 b=1 frame=17 sid=4 group=31 fence=0x2901 pos=532 guard=0 bad=6 seam=1 max=3 varied=5 valid=96
manet-gpu: c30 ns=1 stage=1 gpu=2 check=5 age=8
manet-gpu: c30 done=1 restored=382
manet-c30: draw=17 sid=4 rows=93
manet-frame: shown=17 layers=1 graphics=1 base=4 at=888
"""
        self.assertEqual(wide(s)[1]['used'],93)
        for old,new in [('rows=93','rows=98'),('group=31','group=32'),('draw=17','draw=18'),
                        ('pos=532','pos=531'),('shown=17','shown=18'),('guard=0','guard=1'),('age=8','age=7')]:
            self.assertIsNone(wide(s.replace(old,new)))
