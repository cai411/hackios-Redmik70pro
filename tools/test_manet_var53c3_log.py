import unittest
import test_manet_var53c1_log as c1
from manet_var53c3_log import phases
class Linear(unittest.TestCase):
    data=c1.Direct.data.replace('78','142').replace('manet-gpu: c1 fill=',
        'manet-gpu: c3 context=1\nmanet-gpu: c1 fence=4 actual=4 r=196 w=196 shadow=196 fault=0 intr=0 prot=0 fsr=0x400\nmanet-gpu: c1 fill=')
    def test_fill(self):
        self.assertTrue(all(phases(self.data*2)))
        self.assertEqual(phases(self.data.replace('halt=0x3','halt=0x1')),(True,True,True,True,False))
    def test_guard(self):
        for old,new in [('context=1','context=0'),('pixels=512','pixels=0'),('extra=0','extra=1'),('actual=4','actual=3')]:
            self.assertFalse(phases(self.data.replace(old,new))[3])
