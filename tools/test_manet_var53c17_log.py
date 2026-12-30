import unittest
from test_manet_var53c16_log import record
from manet_var53c17_log import END,DETACHED,check

def fixture():
    events=['samples=4096 seen=0x9 base=0x3','req=1 ack=0x3 hit=1','req=2 ack=0x3 hit=1',
        'quiet=32 low=0x3','fault_mask=0x2','fault_mask=0x3','fault_mask=0x23',
        'cb=0 sync=1 status=0','cb=2 sync=1 status=0','cleared=1','cleared=2','cleared=3',
        'detached=1 fault_mask=0x23 halt=0 ack=0x3 pinned=1']
    return record().replace(END,'\nmanet-gpu: '.join(['c17 '+v for v in events]+[DETACHED,
        'b5f state ctrl=0 global=0 cb=0x400 irq=0 route=0x20000 halt=0 ack=0x3 cm3=0x1']))

class Stop(unittest.TestCase):
    def test_measured_activity(self):
        s=fixture().replace('seen=0x9','seen=0xa').replace('low=0x3','low=0x2')
        self.assertFalse(check(s)['detached'])
        s=s.replace('low=0x2','low=0x2\nmanet-gpu: c17a stable=32 client_level_only=1 arb_activity=1')
        self.assertTrue(check(s)['detached'])
        for a,b in [('seen=0xa','seen=0x8'),('stable=32','stable=1'),('client_level_only=1','client_level_only=0')]:
            self.assertFalse(check(s.replace(a,b))['detached'])
    def test_complete(self):
        s=fixture()
        self.assertTrue(check(s+s)['detached'])
        self.assertFalse(check(record())['detached'])
    def test_bad(self):
        s=fixture()
        for src,dst in [('seen=0x9','seen=0x8'),('req=1 ack=0x3','req=1 ack=0x2'),
            ('sync=1','sync=0'),('fault_mask=0x23','fault_mask=0x3'),('cleared=2','cleared=1'),
            ('route=0x20000','route=2'),('removed=1','removed=0'),('0xa7500002','0xa7500001')]:
            self.assertFalse(check(s.replace(src,dst))['detached'],src)
