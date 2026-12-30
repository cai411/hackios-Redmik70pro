import unittest
from test_manet_var53c9_log import trace
from manet_var53c9a_log import check

def example():
    s=trace().replace('stage=19 match=512','stage=19 match=0').split('manet-gpu: c8 restored=')[0]
    def pas(n):
        return f'manet-gpu: c9a request={n}\nmanet-gpu: c9a cmd={n} status=0 reply=0\n'
    s+=pas(1)+pas(2)+'manet-gpu: c9a payload=1\n'+pas(5)
    for n,p in enumerate((2896,2905,2969,3033,3097),29):
        s+=f'manet-gpu: c1 fence={n} actual={n} r={p} w={p} shadow={p} fault=0 intr=0 prot=0 fsr=0x400\n'
        if n==30:s+='manet-gpu: c9a dma=0x75090001\n'
        if n==31:s+='manet-gpu: c4 stage=30 match=0 changed=0 nz=512 rows=0 extra=0 first=0x5a000000 last=0x5a0001ff\n'
        if n>=32:
            color='0xff269126' if n==32 else '0xff54af54'
            s+=f'manet-gpu: c4 stage={n-1} match=512 changed=512 nz=512 rows=0xff extra=0 first={color} last={color}\n'
        if n>=31:s+=f'manet-gpu: c9a step={n-31} wb=10 rb=18 scan={1 if n==31 else 2} irq=0\n'
    return s+'manet-gpu: c8 restored=1 complete=1 pixels_mask=0x80\n'+pas(6)

class Zap(unittest.TestCase):
    def test_complete(self):
        r=check(example())
        self.assertTrue(r['auth'] and r['dma'] and r['colors'] and r['shutdown'])
        self.assertEqual(r['post_wb'],[10,10,10])
    def test_truncated_or_corrupt(self):
        for key in ('cmd=5 status=0','payload=1','actual=29','dma=0x75090001','stage=30 match=0','stage=32 match=512','pixels_mask=0x80'):
            self.assertFalse(check(example().replace(key,key+'9'))['colors'],key)
        self.assertFalse(check(example().replace('cmd=6 status=0','cmd=6 status=-1'))['shutdown'])
