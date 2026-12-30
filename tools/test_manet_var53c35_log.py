import unittest
from manet_var53c35_log import trace,splits

def example():
    lines=[]
    for i in range(49):
        f=0 if not i else 11+4*((i-1)//6)
        g=0 if not i else 26+(i-1)%6
        j=(i-1)%6 if i else 0
        kick=100*f-50+6*j-(3 if j else 0) if i else 10
        retired=kick+(5 if j else 2)
        begin=retired+2
        lines.append(f'manet-gpu: c33 id={i} slot={j%2} kick={kick} retired={retired} begin={begin} before=0 after={0x2901+i if i%6 else 0}')
        lines.append(f'manet-gpu: c32 tile={i} frame={f} group={g} fence={0x2900+i:#x} pos={457+75*i} guard=0 bad=0 seam=0 max=0 varied=1 valid=98 stage=1 gpu={retired-kick} check=3 saved=0 at={begin+3}')
        if i and not i%6:
            lines.append(f'manet-gpu: c32 batch={i//6} frame={f} sid=3 valid=588 capture=1 queue=2 age=60 at={100*f}')
    lines.append('manet-gpu: c32 hit=12 sid=3 group=26 original=11 valid=588 ns=12 at=1200')
    lines.append('manet-gpu: c32 done=8 restored=382')
    for f in [12,*range(11,40,4)]:
        lines.append(f'manet-c30: draw={f} sid=3 packed=1103823438081 reach=4000,4001,4002,4003,4004,4005')
        lines.append(f'manet-frame: shown={f} layers=1 graphics=1 base=3 at=4301')
    return '\n'.join(lines)


class C35(unittest.TestCase):
    def test_six(self):
        frames,tiles=trace(example(),True)
        self.assertEqual(len(tiles),49)
        self.assertEqual(frames[12]['used'],[1]*6)
        for a,b in [('tile=48','tile=47'),('guard=0','guard=1'),('fence=0x2930','fence=0x292f'),('slot=1','slot=0'),('4004,4005','4004'),('valid=588','valid=392')]:
            with self.subTest(key=a):
                self.assertIsNone(trace(example().replace(a,b),True))
    def test_queue(self):
        plans={11:dict(workers=4,mode=3)}
        s='manet-c30: chunks=11 cursor=80 split=20,20,20,16,0,0,0,0'
        self.assertIn(11,splits(s,plans))
        for a,b in [('80','79'),('16,0','15,1'),('16,0','15,0')]:
            self.assertIsNone(splits(s.replace(a,b),plans))
