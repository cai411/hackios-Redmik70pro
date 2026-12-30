import unittest
from test_manet_var53c20_log import sample
from manet_var53c21_log import check

class Layer(unittest.TestCase):
    def test_compare(self):
        s=sample()
        k=s.rindex('manet-gpu: c1 fence=7 ')
        tile='manet-gpu: c21 shown=1 sid=4 stride=3328 y=880 bgra=26496 varied=1 inverse=26624 packets=16 fence=5 errors=0 pad=0 guards=0\n'
        def ok(t):
            return check(s[:k]+t+s[k:])['verified']
        self.assertTrue(ok(tile))
        self.assertTrue(check(s[:k]+tile+s[k:]+'\n[  241.486463]: '+tile)['verified'])
        self.assertTrue(ok(tile.replace('varied=1','varied=0')))
        self.assertFalse(ok(tile+tile))
        self.assertFalse(ok(''))
        for field in ('shown','sid','bgra','inverse','packets','fence','errors','pad','guards'):
            self.assertFalse(ok(tile.replace(field+'=',field+'=9')),field)
        self.assertFalse(ok(tile.replace('3328','3311')))
        self.assertFalse(check(s+tile+s)['verified'])
