import unittest
from manet_var53b5v_log import power

class Power(unittest.TestCase):
    sample="""manet-gpu: b5u start=1 alloc=4 next=0x60052000 cmd=280/280 msg=76/76 gx_off=1
manet-gpu: b5v dcvs=0xb1031e echo=0xc0041e status=0
manet-gpu: b5v vote=1 cmd=284/284 msg=80/80
manet-gpu: b5v before=0x3 ack=1 irq=0x80000001 live=0 on=1 release=1 after=0x3 off=1
manet-gpu: b5f reset=1
"""
    def test_power(self):
        self.assertEqual(power(self.sample*2),(True,True))
    def test_no_collapse(self):
        self.assertEqual(power(self.sample.replace("after=0x3","after=0")),(True,False))
    def test_invalid(self):
        for a,b in [('before=0x3','before=0'),('ack=1','ack=0'),('live=0','live=2'),
                    ('0x80000001','0xffffffff'),('0x80000001','0x1'),('status=0','status=1'),
                    ('echo=0xc0041e','echo=0x70010a'),('vote=1','vote=0')]:
            self.assertEqual(power(self.sample.replace(a,b)),(False,False),a)
