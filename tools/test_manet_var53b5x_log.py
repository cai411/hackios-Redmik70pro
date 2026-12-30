import unittest
from manet_var53b5x_log import access

class Status(unittest.TestCase):
    sample="""manet-gpu: b5v vote=1 cmd=284/284 msg=80/80
manet-gpu: b5w request=1 before=0x3 prior=0x1 ack=1 irq=0x80000001 live=0 second=0
manet-gpu: b5x status=0x1 status3=0 valid=1
manet-gpu: b5x release_sent=1 irq=0x1 gdsc=0x1 guard=1
manet-gpu: b5v before=0x3
"""
    def test_read(self):
        self.assertEqual(access(self.sample*2),(True,True))
        self.assertEqual(access(self.sample.replace('status3=0','status3=0xffffffff')),(False,True))
        self.assertEqual(access(self.sample.replace('release_sent=1','release_sent=0')),(True,False))
        self.assertEqual(access(self.sample.replace('prior=0x1','prior=0x80000001')),(False,False))
