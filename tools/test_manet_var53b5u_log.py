import unittest
from manet_var53b5u_log import start

class Start(unittest.TestCase):
    sample="""manet-gpu: b5q ifpc=1 sched=1 core=1
manet-gpu: b5u rx=0xb14 data=0x1,0 tx=232 rx_end=36
manet-gpu: b5u rx=0x36e data=0,0 tx=244 rx_end=40
manet-gpu: b5u rx=0x71030a data=0x70010a,0 tx=252 rx_end=44
manet-gpu: b5u start=1 alloc=1 next=0x60042000 cmd=252/252 msg=44/44 gx_off=1
manet-gpu: b5f reset=1
"""
    def test_exchange(self):
        self.assertTrue(start(self.sample*2))
    def test_bad(self):
        self.assertTrue(start(self.sample.replace('reset=1','reset=0')))
        for old,new in [('0x70010a','0x60020e'),('10a,0','10a,1'),('gx_off=1','gx_off=0'),
                        ('0xb14','0xc14'),('252/252','252/253'),
                        ('rx_end=36','rx_end=40'),('core=1','core=0')]:
            self.assertFalse(start(self.sample.replace(old,new)),old)
