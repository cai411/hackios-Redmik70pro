import unittest
from manet_var53c37k_log import desktop
class FrameTest(unittest.TestCase):
    def test_replays(self):
        x='desk37 p=4 n=1 k=1 px=0 cmp=500 base=600 total=700 dt=1100\n'
        y=x.replace('n=1','n=3').replace('px=0','px=4608000').replace('dt=1100','dt=50001')
        r=desktop(x+y+x+y)
        self.assertEqual(r['missing'],1)
        self.assertEqual(r['gesture']['avoided_pct'],50)
        self.assertEqual(r['later']['redraw']['long50'],1)
        for bad in (x.replace('px=0','px=1'),y.replace('k=1','k=0'),y.replace('n=3','n=1')):
            with self.assertRaises(ValueError):desktop(x+bad)
    def test_wait(self):
        a="desk37 p=4 n=13 k=1 px=80 cmp=352 base=700 total=720 dt=70000 gap=69200 hold=30 q=40 prep=10"
        b=desktop(a)['later']['stages']
        self.assertEqual((b['long'],b['gap_majority'],b['gap']['median']),(1,1,69.2))
