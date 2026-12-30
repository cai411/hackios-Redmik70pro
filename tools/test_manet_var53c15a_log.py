from test_manet_var53c15_log import trace
from manet_var53c15a_log import check
import unittest

def sample():
    s=trace().replace('manet-gpu: c15 sleep=1 reset=1 off=1 req=0 rsc=0x1010006 busy=0 hold=1\n','')
    for i in (1,2,3):
        wake=i==2
        s+=f'manet-gpu: c15a begin={i} status={65536 if wake else 0} busy={int(wake)} ack={int(wake)}\n'
        s+=f'manet-gpu: c15a end={i} hit=1 reply={2 if wake else 1} req=0 status={0 if wake else 65536} busy={int(not wake)} valid=1\n'
    return s+'manet-gpu: c15a cycle=1 reset=1 off=1 req=0 rsc=65536 busy=1 hold=1\n'

class Cycle(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(check(sample())['cycle'])
        self.assertFalse(check(trace())['cycle'])
    def test_bad(self):
        for key in ('reply=2','begin=2','end=3','busy=0 valid=1','status=65536','cycle=1','req=0'):
            self.assertFalse(check(sample().replace(key,key+'9'))['cycle'],key)
