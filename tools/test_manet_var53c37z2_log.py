import unittest
from manet_var53c37z2_log import scanline

S="""manet-z2: native seq=64 mode=0 min=3 max=155 frac=120 model_diff=0 first=0 last=af00e500
manet-z2: stage rc=0 err=0 bytes=42528
manet-z2: done calls=100 mode=0 nonflat=2 reject=0 state=3
manet-z2: input model_diff=0 frac=120 min=3 max=155
manet-z2: row pixels=256 batches=4 diff=82 bad=0 max=1 guard=0 unwritten=0 elapsed_ns=1700000
"""
class Scanline(unittest.TestCase):
    def test_dual_logs(self):
        self.assertTrue(scanline(S+S)['verified'])
    def test_invalid(self):
        for a,b in [('model_diff=0','model_diff=1'),('state=3','state=4'),('batches=4','batches=3'),
                    ('max=1 ','max=3 '),('unwritten=0','unwritten=1'),('guard=0','guard=1'),
                    ('max=155','max=3'),('native','skip'),('rc=0','rc=-1'),
                    ('frac=120 min','frac=85 min'),('bytes=42528','bytes=1024'),('bad=0','bad=1')]:
            with self.subTest(key=a):
                self.assertFalse(scanline(S.replace(a,b))['verified'])
