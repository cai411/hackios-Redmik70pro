import unittest
from test_manet_var53c4_log import fixture
from manet_var53c5_log import check

def complete():
    rows=fixture().splitlines()
    halt=rows.pop()
    for n,p in enumerate((937,946,1120,1157),8):
        rows.append(f'manet-gpu: c1 fence={n} actual={n} r={p} w={p} shadow={p} fault=0 intr=0 prot=0 fsr=0x400')
        if n in (8,11):
            colors='red=0x27 green=0xb4' if n==8 else 'red=0x61 green=0xca'
            rows.append(f'manet-gpu: c5 regs={n} count=0x321 ctl=0xf03080 fmt=0x30 base=0x61049400 pitch=0x4 br=0x7003f '+colors)
        if n==9:rows.append('manet-gpu: c5 sram=1 before=0 after=0x1 status=0x1')
        if n==10:rows.append('manet-gpu: c4 stage=4 match=512 changed=512 nz=512 rows=0xff extra=0 first=0xff61ca61 last=0xff61ca61')
    return '\n'.join(rows+[halt])

class State(unittest.TestCase):
    def test_good(self):
        r=check(complete())
        self.assertTrue(all(r[k] for k in ('regs8','regs11','third','sram','retired','halt')))
        self.assertFalse(r['off'])
    def test_fail(self):
        for a,b in [('sram=1','sram=0'),('actual=9','actual=8'),('stage=4 match=512','stage=4 match=0')]:
            self.assertFalse(check(complete().replace(a,b))['third'])
    def test_regs(self):
        r=check(complete().replace('red=0x61','red=0'))
        self.assertTrue(r['regs8'] and r['retired'] and not r['regs11'])
