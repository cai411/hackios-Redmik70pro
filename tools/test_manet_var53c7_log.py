import unittest
from manet_var53c7_log import check
from test_manet_var53c6a_log import trace

def fixture():
    s=trace().split('manet-gpu: c1 fence=17 ')[0]
    for n,p in enumerate((1884,1895,1962,2029,2096),17):
        s+=f'manet-gpu: c1 fence={n} actual={n} r={p} w={p} shadow={p} fault=0 intr=0 prot=0 fsr=0x400\n'
        if n==18:s+='manet-gpu: c7 reverse=512 distinct=512\nmanet-gpu: c4 stage=9 match=0 changed=0 nz=512 rows=0 extra=0 first=0 last=0\n'
        if n<19:continue
        k=n-19
        c=('0xff377c37','0xff49ad49','0xff6be26b')[k]
        s+=f'manet-gpu: c7 path={k} ack=1 marker=0x7507000{k} diff=512 blocks=32 hit=24 read=0 write=32 drop=0\n'
        s+=f'manet-gpu: c4 stage={10+k} match=512 changed=512 nz=512 rows=0xff extra=0 first={c} last={c}\n'
    return s+'manet-gpu: c7 mask=0x7\nmanet-gpu: c6 restored=1 verified=1\n'

class Clean(unittest.TestCase):
    def test_full(self):
        self.assertTrue(check(fixture())['verified'])
    def test_negative(self):
        for key in ('marker=0x75070001','actual=20','reverse=512','match=512','restored=1','distinct=512'):
            self.assertFalse(check(fixture().replace(key,key[:-1]))['verified'])
    def test_single(self):
        t=fixture().replace('stage=10 match=512','stage=10 match=0').replace('mask=0x7','mask=0x6')
        self.assertTrue(check(t)['verified'])
