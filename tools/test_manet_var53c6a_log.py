import unittest
from test_manet_var53c6_log import fixture
from manet_var53c6a_log import check

def trace():
    s=fixture().replace('busy=100 alive=25 valid=512 in=32 out=32','blocks=4 hit=0 read=0 write=4 drop=0')
    for n,p in enumerate((1300,1364,1375),15):
        s+=f'\nmanet-gpu: c1 fence={n} actual={n} r={p} w={p} shadow={p} fault=0 intr=0 prot=0 fsr=0x400'
        if n==15:s+='\nmanet-gpu: c6a copy equal=512 seed=0 ib=512 first=0xff72e372 last=0xff72e372'
        if n==16:s+='\nmanet-gpu: c6a alt same=0 pixels=512 extra=0 blocks=4 hit=0 read=0 write=4 drop=0\nmanet-gpu: c4 stage=8 match=512 changed=512 nz=512 rows=0xff extra=0 first=0xff72e372 last=0xff72e372'
        if n==17:s+='\nmanet-gpu: c6a reverse equal=512\nmanet-gpu: c4 stage=9 match=512 changed=512 nz=512 rows=0xff extra=0 first=0xff168516 last=0xff168516'
    return s

class Copies(unittest.TestCase):
    def test_positive(self):
        self.assertTrue(check(trace())['verified'])
    def test_negative(self):
        for a in ['copy equal=512','pixels=512','reverse equal=512','actual=16','stage=9 match=512']:
            self.assertFalse(check(trace().replace(a,a[:-1])).get('verified'))
