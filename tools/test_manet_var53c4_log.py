import unittest
from manet_var53c4_log import POS, phases

def fixture():
    rows=['c1 setup=1']
    for n,p in enumerate(POS,1):
        rows.append(f'c1 fence={n} actual={n} r={p} w={p} shadow={p} fault=0 intr=0 prot=0 fsr=0x400')
        if n==2:rows.append('c1 dma=1 value=0xa7500001')
        if n==3:rows.append('c4 stage=0 match=512 changed=0 nz=512 rows=0 extra=0 first=0x5a000000 last=0x5a0001ff')
        if n>=5:
            c='0xff398039' if n<7 else '0xff27b427'
            rows.append(f'c4 stage={n-4} match=512 changed=512 nz=512 rows=0xff extra=0 first={c} last={c}')
    rows.append('c1 halt=0x3 init=1 dma=1 fill=1')
    return '\n'.join('manet-gpu: '+r for r in rows)

class Pixel(unittest.TestCase):
    def test_complete(self):
        self.assertTrue(all(phases(fixture()).values()))
    def test_fault(self):
        for a,b in [('extra=0','extra=1'),('actual=4','actual=3'),('stage=0 match=512','stage=0 match=511'),('0xff27b427','0xff398039')]:
            self.assertFalse(phases(fixture().replace(a,b))['br'])
    def test_br_only(self):
        r=phases(fixture().replace('stage=1 match=512','stage=1 match=0'))
        self.assertTrue(r['br'] and not r['baseline'])
