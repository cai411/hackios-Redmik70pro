import unittest
from manet_var53c1_log import phases
class Direct(unittest.TestCase):
    data='\n'.join('manet-gpu: c1 '+s for s in """setup=1
fence=1 actual=1 r=15 w=15 shadow=15 fault=0 intr=0 prot=0 fsr=0x400
fence=2 actual=2 r=24 w=24 shadow=24 fault=0 intr=0 prot=0 fsr=0x400
dma=1 value=0xa7500001
fence=3 actual=3 r=78 w=78 shadow=78 fault=0 intr=0 prot=0 fsr=0x400
fill=1 pixels=512 extra=0 first=0xff398039 last=0xff398039
halt=0x3 init=1 dma=1 fill=1""".splitlines())+'\n'
    def test_complete(self):
        self.assertTrue(all(phases(self.data*2)))
    def test_stale(self):
        self.assertFalse(any(phases(self.data.replace('actual=1','actual=0'))))
    def test_failed(self):
        for x,y in [('extra=0','extra=1'),('value=0xa7500001','value=0'),('actual=3','actual=2'),
                    ('pixels=512','pixels=511'),('prot=0','prot=1'),('r=78','r=77')]:
            self.assertFalse(phases(self.data.replace(x,y))[2],x)
