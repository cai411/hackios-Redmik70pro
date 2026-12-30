import unittest
from test_manet_var53c8_log import fixture as warm
from manet_var53c9_log import check

def trace():
    s=warm()
    a=s.index('manet-gpu: c1 fence=5 ')
    b=s.index('manet-gpu: c1 fence=7 ')
    out=s[:a]+'manet-gpu: c9 zap managed=0 avail=0x1f rc=0 pas13=0x1 auth=0\nmanet-gpu: c9 first enabled=1 irq=0 status=0x1\n'
    for i,stage in enumerate((1,21,2,23)):
        if i in (0,2):
            n,p=(5,716) if not i else (6,726)
            out+=f'manet-gpu: c1 fence={n} actual={n} r={p} w={p} shadow={p} fault=0 intr=0 prot=0 fsr=0x400\n'
        out+=f'manet-gpu: c9 sample={i} wb={i} rb=0 w0=0 w1=0 irq=0 status=0x1\n'
        out+=f'manet-gpu: c4 stage={stage} match=512 changed=512 nz=512 rows=0xff extra=0 first=0xff398039 last=0xff398039\n'
    return out+'manet-gpu: c9 restored=1 ok=1\n'+s[b:]

class Cold(unittest.TestCase):
    def test_first(self):
        r=check(trace())
        self.assertTrue(r['first_fill'] and r['pas_supported'] and r['complete'])
        self.assertEqual(r['cold_wb'],[0,1,2,3])
    def test_negative(self):
        for a,b in [('sample=2','sample=4'),('irq=0 status','irq=0x10000000 status'),('stage=23 match=512','stage=23 match=0'),('c9 restored=1','c9 restored=0')]:
            self.assertFalse(check(trace().replace(a,b))['first_fill'])
