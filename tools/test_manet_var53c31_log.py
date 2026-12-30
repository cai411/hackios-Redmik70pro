from manet_var53c31_log import rows31
import unittest

class Reuse(unittest.TestCase):
    def test_account(self):
        s="""manet-gpu: c30 b=0 frame=0 sid=0 group=0 fence=0x2900 pos=457 guard=0 bad=9 seam=2 max=2 varied=10 valid=98
manet-gpu: c30 ns=0 stage=1 gpu=2 check=5 age=0
manet-gpu: c31 fresh=17 capture=401 queue=716
manet-gpu: c30 b=1 frame=17 sid=4 group=31 fence=0x2901 pos=532 guard=0 bad=6 seam=1 max=3 varied=5 valid=96
manet-gpu: c30 ns=1 stage=1 gpu=2 check=5 age=1125
manet-c30: draw=17 sid=4 rows=93
manet-frame: shown=17 layers=1 graphics=1 base=4 at=888
manet-gpu: c31 hit=18 sid=6 group=31 original=17 valid=96 ns=899
manet-c30: draw=18 sid=6 rows=96
manet-frame: shown=18 layers=1 graphics=1 base=6 at=999
manet-gpu: c30 done=1 restored=382
"""
        _,fresh,hits=rows31(s)
        self.assertEqual([fresh[0]['used'],hits[0]['used']],[93,96])
        for a,b in [('queue=716','queue=1'),('original=17','original=19'),('valid=96 ns','valid=95 ns'),
                    ('shown=18','shown=19'),('rows=96','rows=97'),('hit=18','hit=17')]:
            self.assertIsNone(rows31(s.replace(a,b)))
        self.assertIsNone(rows31(s+''.join(f'manet-gpu: c31 hit={n} sid=4 group=31 original=17 valid=96 ns=20\n' for n in (19,20,21))))
