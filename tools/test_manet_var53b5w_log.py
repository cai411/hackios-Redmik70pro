import unittest
from manet_var53b5w_log import observation

class Observation(unittest.TestCase):
    sample="""manet-gpu: b5v vote=1 cmd=284/284 msg=80/80
manet-gpu: b5w request=1 before=0x3 prior=0x1 ack=1 irq=0x80000001 live=0 second=0
"""
    def test_new_ack(self):
        self.assertTrue(observation(self.sample*2))
    def test_invalid(self):
        for old,new in [('prior=0x1','prior=0x80000001'),('before=0x3','before=0'),
                        ('irq=0x80000001','irq=0xffffffff'),('live=0','live=0x2'),
                        ('second=0','second=0x3'),('ack=1','ack=0'),('vote=1','vote=0')]:
            self.assertFalse(observation(self.sample.replace(old,new)),old)
