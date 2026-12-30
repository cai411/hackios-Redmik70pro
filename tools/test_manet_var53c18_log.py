import unittest
from test_manet_var53c16_log import record
from manet_var53c16_log import END,warm_frames
from manet_var53c18_log import RESTORE,STOP,WAKE,THIRD,DETACHED,check,trace,hashes

def sample():
    early=record().split('manet-gpu: '+END)[0]
    last=early.split('manet-gpu: c16 pass=2 release=1\n')[1]
    last=last.replace('0x80030c','0x90030c').replace('0xa7500002','0xa7500003')
    last=last.replace('manet-gpu: c1 dma=',trace(['c16a warm=2 sqe=0x61000000,0 r=0 w=0 ctl=0 fault=0 intr=0',
        'c1 setup=1'])+'manet-gpu: c1 dma=')
    last=last.replace('rsc=65536 busy=1','rsc=0x1010006 busy=0x1').replace('status=65536 busy=1','status=0x1010006 busy=1')
    for x,y in zip(warm_frames(),hashes()):last=last.replace(hex(x),hex(y))
    return early+trace(STOP+RESTORE+WAKE+['c16 wake=1 retained=0x8b init=0x100 hfi=0x1/0x1',
        'c16 staged=1 init=0 hfi=0/0x1 ctrl=0x1 gfx=0x3',THIRD])+last+trace(STOP+[DETACHED,
        'b5f state ctrl=0 global=0 cb=0x400 irq=0 route=0x20000 halt=0 ack=0x3 cm3=0x1'])

class Rebind(unittest.TestCase):
    def test_complete(self):
        s=sample()
        self.assertTrue(check(s+s)['verified'])
        self.assertFalse(check(record()*2)['verified'])
    def test_failures(self):
        s=sample()
        for token in ('c18 roots=2','c18 cb=2 sync=1','c18 sid=1','0x90030c','0xa7500003',
                      'cleared=3',hex(next(hashes())),'removed=1'):
            self.assertIn(token,s)
            self.assertFalse(check(s.replace(token,token+'9',1))['verified'],token)
