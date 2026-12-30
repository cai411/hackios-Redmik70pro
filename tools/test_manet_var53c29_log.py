import unittest
from manet_var53c29_log import tiles

class Tiles(unittest.TestCase):
    def test_phase(self):
        for y in range(1,24):
            self.assertEqual(((2*y+1)*14-25)*128//25,
                ((2*(y+3000)+1)*1792-3200)*128//3200-1680*256)
        for x in range(1440):
            j=x//720
            self.assertEqual(((2*x+1)*828-1440)*128//1440,
                ((2*(x%720)+1)*414-720)*128//720+414*256*j)
    def test_evidence(self):
        s="""manet-gpu: c29 b=0 frame=0 sid=0 fence=0x2900 pos=527 guard=0 bad=100 seam=2 max=1 varied=200 mask=0
manet-gpu: c29 ns=0 stage=1 gpu=3 check=5 age=0
manet-gpu: c29 b=1 frame=20 sid=7 fence=0x2901 pos=672 guard=0 bad=1 seam=0 max=1 varied=4 mask=0x7ffffe
manet-gpu: c29 ns=1 stage=3 gpu=4 check=5 age=13
manet-gpu: c29 done=1 restored=382
manet-c29: draw=20 sid=7 mask=0x6
manet-frame: shown=20 layers=1 graphics=1 base=7 at=123
"""
        self.assertEqual(tiles(s)[1]['used_rows'],2)
        for old,new in [('mask=0x6','mask=0x7'),('draw=20','draw=21'),('guard=0','guard=2'),
                        ('shown=20','shown=21'),('0x2901','0x2900'),('restored=382','restored=381')]:
            self.assertIsNone(tiles(s.replace(old,new)))

        t=s.replace('mask=0x7ffffe','mask=0x7fffff')+'manet-gpu: c29a frame=20 band=50 corrected=1\n'
        self.assertEqual(tiles(t)[1]['band'],50)
        for a,b in [('corrected=1','corrected=0'),('band=50','band=127'),('max=1 varied=4','max=3 varied=4')]:
            self.assertIsNone(tiles(t.replace(a,b)))
