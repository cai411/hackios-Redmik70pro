import unittest
from test_manet_var53c14a_log import fixture
from manet_var53c15_log import check

def trace():
    rows=[]
    def stage(n,cmd,msg):
        rows.append(f'stage={n} level=0 gfx={3 if n==3 else 0} busy=0 busy2=0 irq=0 cmd={cmd} msg={msg}')
    for n in (0,1):stage(n,'228/228','24/24')
    rows.append('counter=0 request=0x700321 freq=1 bw=1')
    stage(2,'232/232','24/28')
    rows.append('ack=0x610321 echo=0x700321 status=0')
    stage(3,'232/232','28/28')
    rows+=['retired=1 prepared=1','sleep=1 reset=1 off=1 req=0 rsc=0x1010006 busy=0 hold=1']
    return fixture()+''.join('manet-gpu: c15 '+s+'\n' for s in rows)+'manet-gpu: b5v before=0x3 release=1 off=1\nmanet-gpu: b5f end phase=9 fw=1 hfi=1 ack=1 reset=1 drain=0 removed=0 hold=1\n'

class Sleep(unittest.TestCase):
    def test_sleep(self):
        r=check(trace())
        self.assertTrue(r['sleep'] and r['ack'] and r['prepared'] and not r['released'])
    def test_partial(self):
        for key in ('echo=0x700321','stage=3','msg=24/28','prepared=1','busy=0 hold','reset=1','req=0','release=1 off=1'):
            self.assertFalse(check(trace().replace(key,key+'9'))['sleep'],key)
