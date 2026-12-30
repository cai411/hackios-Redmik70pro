import unittest
from manet_var53c32a_log import trace

def example():
    lines=[]
    for i in range(33):
        f=0 if not i else 11+4*((i-1)//4)
        g=0 if not i else 26+(i-1)%4
        lines.append(f'manet-gpu: c32 tile={i} frame={f} group={g} fence={0x2900+i:#x} pos={457+75*i} guard=0 bad=0 seam=0 max=0 varied=1 valid=98 stage=1 gpu=2 check=3 saved=0 at={100*f-20+(i-1)%4 if i else 1}')
        if i and not i%4:
            lines.append(f'manet-gpu: c32 batch={i//4} frame={f} sid=3 valid=392 capture=1 queue=2 age=30 at={100*f}')
    lines.append('manet-gpu: c32 hit=12 sid=3 group=26 original=11 valid=392 ns=12 at=1200')
    lines.append('manet-gpu: c32 done=8 restored=382')
    for f in [12,*range(11,40,4)]:
        lines.append(f'manet-c30: draw={f} sid=3 packed=16843009 reach=4000,4001,4002,4003')
        lines.append(f'manet-frame: shown={f} layers=1 graphics=1 base=3 at=4301')
    return '\n'.join(lines)

class C32a(unittest.TestCase):
    def test_complete(self):
        frames,tiles=trace(example())
        self.assertEqual(len(tiles),33)
        self.assertEqual(frames[12]['used'],[1]*4)
    def test_reject(self):
        for a,b in [('tile=32','tile=31'),('guard=0','guard=1'),('group=28','group=27'),
                    ('original=11','original=9'),('fence=0x291f','fence=0x2900'),
                    ('packed=16843009','packed=1677721600'),('shown=12','shown=13'),
                    ('saved=0','saved=99'),('at=1080','at=1111'),('age=30','age=12'),('sid=3 packed','sid=4 packed')]:
            with self.subTest(a=a):
                self.assertIsNone(trace(example().replace(a,b)))
