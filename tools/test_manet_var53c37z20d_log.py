import unittest
from manet_var53c37z20d_log import desktop

GPU='manet-c30: d30 f=30 s=11 m=1 l=1 n=14 e=14350 px=4608000 c=1 t=600 g=12200 w=13501 b=1111 v=143 d=2 r=16 bad=0 h=54245143 err=0'
SWAP='manet-c30: desk37 p=8 n=30 k=0 px=4608000 cmp=600 base=15000 total=16000 dt=20300 gap=4255 hold=2 q=22 prep=3 id=30 cap=4 workers=0 begin=1111025 end=1114672 done=1130700'

class Desktop(unittest.TestCase):
    def test_matched(self):
        r=desktop(GPU+'\n'+SWAP)
        self.assertEqual(r['verified_gpu_swaps'],1)
        self.assertEqual(r['whole'],1)
        self.assertEqual(r['tail']['gpu'],1)
        self.assertEqual(r['phases'][8]['p95_ms'],20.3)
        self.assertIsNone(r['panel_fps'])
    def test_missing(self):
        self.assertEqual(desktop(SWAP)['tail']['unconfirmed'],1)
        self.assertEqual(desktop('')['tail']['samples'],0)
    def test_corruption(self):
        for before,after in [('e=14350','e=14351'),('v=143','v=20'),('bad=0','bad=1'),
            ('r=16','r=0'),('d=2','d=5'),('s=11','s=0'),('err=0','err=1')]:
            with self.subTest(before=before):
                self.assertEqual(desktop(GPU.replace(before,after)+'\n'+SWAP)['tail']['gpu'],0)
    def test_duplicate_record(self):
        self.assertTrue(desktop(GPU+'\n'+GPU)['errors'])
    def test_gap(self):
        r=desktop(SWAP+'\n'+SWAP.replace('n=30','n=33'))
        self.assertIsNone(r['tail']['swap_hz'])
    def test_ui_duplicate(self):
        r=desktop(GPU.replace('m=1','m=2').replace('px=4608000','px=0')+'\n'+SWAP.replace('px=4608000','px=0'))
        self.assertEqual(r['tail']['duplicate'],1)
        self.assertEqual(r['verified_gpu_swaps'],0)
