import unittest
from test_manet_var53c5_log import complete
from manet_var53c6_log import check

def fixture():
    rows=[complete()]
    for i,(p,c) in enumerate(((1216,'0xff398039'),(1280,'0xff489d48'),(1289,'0xff72e372'))):
        n=12+i
        markers='0,0' if i<2 else '0x6b01,0x6b02'
        rows.append(f'manet-gpu: c1 fence={n} actual={n} r={p} w={p} shadow={p} fault=0 intr=0 prot=0 fsr=0x400')
        rows.append(f'manet-gpu: c6 path={i} done=1 busy=100 alive=25 valid=512 in=32 out=32 ib={markers}')
        rows.append(f'manet-gpu: c4 stage={5+i} match=512 changed=512 nz=512 rows=0xff extra=0 first={c} last={c}')
    return '\n'.join(rows)

class Readback(unittest.TestCase):
    def test_verified(self):
        r=check(fixture())
        self.assertTrue(r['direct'] and r['ib'] and not r['restore'])
    def test_incomplete(self):
        for a,b in [('0x6b02','0'),('actual=13','actual=12'),('stage=7 match=512','stage=7 match=511'),('extra=0','extra=1')]:
            self.assertFalse(check(fixture().replace(a,b)).get('ib'))
    def test_separate(self):
        r=check(fixture().replace('stage=6 match=512','stage=6 match=0'))
        self.assertTrue(r['ib'] and not r['direct'])
