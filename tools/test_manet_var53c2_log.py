from test_manet_var53c1_log import Direct as C1
from manet_var53c2_log import phases
import unittest

class Indirect(unittest.TestCase):
    data=C1.data.replace('78','70').replace('manet-gpu: c1 fill=', 'manet-gpu: c2 ib=0x75000011,0x75000022 done=1\nmanet-gpu: c1 fill=')
    def test_complete(self):
        self.assertTrue(all(phases(self.data*2)))
    def test_reject_missing(self):
        for old,new in [('0x75000011','0'),('0x75000022','0'),('done=1','done=0'),('extra=0','extra=1'),('r=70','r=78')]:
            self.assertFalse(phases(self.data.replace(old,new))[3])
        self.assertFalse(phases(C1.data)[3])
