import unittest
from manet_var53c33_log import trace

def example():
    lines=[]
    for i in range(33):
        f=0 if not i else 11+4*((i-1)//4)
        g=0 if not i else 26+(i-1)%4
        j=(i-1)%4 if i else 0
        kick=100*f-50+6*j-(3 if j else 0) if i else 10
        retired=kick+(5 if j else 2)
        begin=retired+2
        lines.append(f'manet-gpu: c33 id={i} slot={j%2} kick={kick} retired={retired} begin={begin} before=0 after={0x2901+i if i%4 else 0}')
        lines.append(f'manet-gpu: c32 tile={i} frame={f} group={g} fence={0x2900+i:#x} pos={457+75*i} guard=0 bad=0 seam=0 max=0 varied=1 valid=98 stage=1 gpu={retired-kick} check=3 saved=0 at={begin+3}')
        if i and not i%4:
            lines.append(f'manet-gpu: c32 batch={i//4} frame={f} sid=3 valid=392 capture=1 queue=2 age=60 at={100*f}')
    lines.append('manet-gpu: c32 hit=12 sid=3 group=26 original=11 valid=392 ns=12 at=1200')
    lines.append('manet-gpu: c32 done=8 restored=382')
    for f in [12,*range(11,40,4)]:
        lines.append(f'manet-c30: draw={f} sid=3 packed=16843009 reach=4000,4001,4002,4003')
        lines.append(f'manet-frame: shown={f} layers=1 graphics=1 base=3 at=4301')
    return '\n'.join(lines)

class C33(unittest.TestCase):
    def test_complete(self):
        frames,tiles=trace(example())
        self.assertEqual(len(tiles),33)
        self.assertEqual(frames[12]['used'],[1]*4)
    def test_reject(self):
        for a,b in [('tile=32','tile=31'),('guard=0','guard=1'),('group=28','group=27'),
                    ('original=11','original=9'),('fence=0x291f','fence=0x2900'),
                    ('packed=16843009','packed=1677721600'),('shown=12','shown=13'),
                    ('saved=0','saved=99'),('at=1057','at=1111'),('slot=1','slot=0'),('before=0','before=2'),('kick=1050','kick=1055'),('age=60','age=12'),('sid=3 packed','sid=4 packed')]:
            with self.subTest(a=a):
                self.assertIsNone(trace(example().replace(a,b)))

    def test_raw(self):
        s=example()
        tail=s[s.index('manet-gpu: c32 tile=5 '):]
        valid=s[:-len(tail)]+tail.replace('saved=0','saved=98')
        self.assertIsNotNone(trace(valid,raw=True))
        self.assertIsNone(trace(valid.replace('saved=0','saved=98'),raw=True))
        self.assertIsNone(trace(valid.replace('varied=1','varied=2',2),raw=True))
        self.assertIsNone(trace(valid.replace('saved=98','saved=97'),raw=True))
