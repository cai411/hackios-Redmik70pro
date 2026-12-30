import unittest
from manet_var53c_log import steps

class TestCP(unittest.TestCase):
    fixture='\n'.join('manet-gpu: c53 '+s for s in """cb0 begin sid=0 pages=42 irq=709
published=1 ctl=0x27 fsr=0 global=0 irq=0
registers begin
cgc=1
bases=1
send=0xd00b83
reply=0xc10383 echo=0xd00b83 status=0 cmd=296/296 msg=80/84
init=1 fsr=0x400
send=0xe00883
reply=0xd10383 echo=0xe00883 status=0 cmd=304/304 msg=84/88
proof reply=1 bad=0 first=0x534d3836 last=0x13579bdf executed=1
final fsr=0x400 global=0 irq=0 info=0x80000001""".splitlines())+'\n'
    def test_proof(self):
        self.assertEqual(steps(self.fixture*2),(True,True,True,True))
    def test_invalid(self):
        for old,new in [('irq=0','irq=4'),('bad=0','bad=1'),('echo=0xe00883','echo=0xd00b83'),
                        ('fsr=0x400','fsr=0x402'),('status=0','status=1'),('84/88','84/92'),
                        ('0x13579bdf','0'),('cgc=1','cgc=0')]:
            self.assertFalse(steps(self.fixture.replace(old,new))[-1],old)
    def test_init_only(self):
        self.assertEqual(steps(self.fixture.split('send=0xe')[0]),(True,True,True,False))
