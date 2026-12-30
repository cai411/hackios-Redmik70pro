import unittest
from manet_var53c8_log import check
from test_manet_var53c7_log import fixture as previous

def fixture():
    s=previous()+'manet-gpu: c8 en=0 sel=0 cfg=0x17164e4f mask=0xf count=4\n'
    for k,p in enumerate((2102,2622,2633,2697,2761,2825,2889)):
        n=k+22
        wb=(2,66,66,2,2,2,66)[k]
        s+=f'manet-gpu: c1 fence={n} actual={n} r={p} w={p} shadow={p} fault=0 intr=0 prot=0 fsr=0x400\n'
        s+=f'manet-gpu: c8 step={k} done=1 wb={wb} rb=0 w0=0 w1=0 ccu=0\n'
        s+=f'manet-gpu: c4 stage={k+13} match=512 changed=512 nz=512 rows=0xff extra=0 first=0xff73b84d last=0xff73b84d\n'
    return s+'manet-gpu: c8 restored=1 complete=1 pixels_mask=0x40\n'

class Bus(unittest.TestCase):
    def test_comparison(self):
        r=check(fixture())
        self.assertTrue(r['complete'] and r['uint'] and r['bus'] and not r['rgba'])
        self.assertEqual((r['rgba_delta'],r['uint_delta']),(0,64))
    def test_bad(self):
        for key in ('cfg=0x17164e4f','actual=25','extra=0','pixels_mask=0x40'):
            self.assertFalse(check(fixture().replace(key,key[:-1]))['complete'])
    def test_no_traffic(self):
        self.assertFalse(check(fixture().replace('wb=66','wb=2'))['bus'])
