import unittest
from test_manet_var53c18_log import sample
from manet_var53c19_log import check,PROBE,DONE,trace,SLEEP

def service():
    lines=[]
    for row in sample().splitlines():
        v=row.removeprefix('manet-gpu: ')
        if v.startswith('c16 pass=1'):
            lines.extend([PROBE,'c19 submit=1 bg=0xff112030 previous=0'])
        if v.startswith('c15a ') and v not in ('c15a begin=2 status=0x1010006 busy=0x1 ack=0x1',
            'c15a end=2 hit=1 reply=0x3 req=0 status=0x1000000 busy=0 valid=1'):
            if not v.startswith('c15a cycle='):continue
            lines+=SLEEP[:-1]
            v=SLEEP[-1]
        if v.startswith('c16 pass='):n=int(v[9])
        if v.startswith('c1 dma=') and n!=3:lines.append('c1 setup=1')
        lines.append(v)
        if v==SLEEP[-1] and n==1 or v.startswith('c17 detached='):
            lines.extend([f'c19 returned={n} busy=0 sleep=1 detached={int(n>1)}',
                f'c19 idle={n} duplicate_rejected=1 reset=1 gx_off=1'])
            if n<3:lines.append(f'c19 submit={n+1} bg={("0xff914060","0xff3870a0")[n-1]} previous={n}')
    return trace(lines+[DONE])
class Service(unittest.TestCase):
    def test_success(self):
        s=service()
        self.assertTrue(check(s+s)['verified'])
        self.assertFalse(check(sample())['verified'])
    def test_failures(self):
        s=service()
        for token in (PROBE,'returned=1 busy=0','idle=2','duplicate_rejected=1','previous=2',
                      '0x90030c','c18 roots=2','cleared=3',DONE):
            self.assertFalse(check(s.replace(token,token+'9'))['verified'],token)
