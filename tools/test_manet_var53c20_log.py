import unittest
from test_manet_var53c19_log import service
from manet_var53c18_log import hashes
from manet_var53c20_log import check,live_hashes,trace,DETACHED,STATE

def sample():
    s=service()
    fourth=s.split('manet-gpu: c19 submit=3 bg=0xff3870a0 previous=2\n')[1].split('manet-gpu: c19 returned=3')[0]
    for old,new in zip(hashes(),live_hashes()):fourth=fourth.replace(hex(old),hex(new))
    fourth=fourth.replace('pass=3','pass=4').replace('0x90030c','0xa0030c').replace('0xa7500003','0xa7500004')
    return (s+trace(['c20 armed=1'])+'manet-frame: shown=1 layers=1 graphics=1 base=4 at=200\n'+
        trace(['c20 worker=1 shown=1 previous=3 idle=1','c19 submit=4 bg=0xff2655b0 previous=3'])+
        fourth+trace(['c20 returned=1 done=4 busy=0 failed=0 detached=1 shown=2',DETACHED,STATE,
            'c20 complete=1 idle=1 irq=0 latest=3']))

class Worker(unittest.TestCase):
    def test_both_low(self):
        s=sample().replace('seen=0xa','seen=0xb')
        self.assertFalse(check(s)['verified'])
        s=s.replace('low=0x2','low=0x3')
        self.assertFalse(check(s)['verified'])
        self.assertTrue(check(s.replace('client_level_only=1','client_level_only=0'))['verified'])
    def test_pass(self):
        s=sample()
        self.assertTrue(check(s+s)['verified'])
        self.assertFalse(check(service())['verified'])
    def test_failures(self):
        s=sample()
        for token in ('worker=1','0xa0030c','0xa7500004','done=4','previous=3','armed=1',
                      'complete=1 idle=1','graphics=1',hex(next(live_hashes()))):
            self.assertIn(token,s)
            self.assertFalse(check(s.replace(token,token+'9'))['verified'],token)
        for a,b in [('base=4 at','base=0 at'),('layers=1 graphics','layers=0 graphics'),('latest=3','latest=1')]:
            self.assertFalse(check(s.replace(a,b))['verified'])
