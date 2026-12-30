import unittest
from manet_var53c37z_log import replay
SAMPLE="""manet-y2: stage rc=0 err=0 min=0 max=255 ns=400
manet-y2: shadow w=256 h=192 src=230x176 pixels=49152 diff=100 bad=0 tol=2 max=1 guard=0 gpu_ns=123 ref_ns=400
"""
class Shadow(unittest.TestCase):
    def test_match(self):
        self.assertTrue(replay(SAMPLE)['verified'])
    def test_reject(self):
        for a,b in [('rc=0','rc=-1'),('guard=0','guard=1'),('bad=0','bad=3'),
                    ('max=1 ','max=3 '),('max=255','max=0'),('ref_ns=400','ref_ns=1'),
                    ('49152','16'),('stage','skip'),('shadow','gpu failure')]:
            with self.subTest(a=a):
                self.assertFalse(replay(SAMPLE.replace(a,b))['verified'])
