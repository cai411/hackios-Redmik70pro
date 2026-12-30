import unittest
from test_manet_var53c20_log import sample
from manet_var53c22_log import check

class Pair(unittest.TestCase):
    def test_pair(self):
        s=sample().replace('at=200\n','at=200\nmanet-frame: shown=2 layers=1 graphics=1 base=6 at=300\n')
        k=s.rindex('manet-gpu: c1 fence=7 ')
        pair="""manet-gpu: c22 slot=0 shown=1 sid=4 stride=3328 y=880 pixels=13248 capture=99 errors=0
manet-gpu: c22 slot=1 shown=2 sid=6 stride=3328 y=880 pixels=13248 capture=100 errors=0
manet-gpu: c22 packets=8+8 marks=0x2201/5 pending=1 changed=30 pad=0 guards=0
manet-gpu: c22 hz=19200000 stage=3000 post=84 first=192 both=384 verify=2500
"""
        s=s[:k]+pair+s[k:]
        self.assertEqual(check(s+pair)['us']['both_observed'],20)
        from manet_var53c22a_log import check as confirm, MARK
        retry=s.replace(pair,'manet-gpu: '+MARK+'\n'+pair)
        self.assertTrue(confirm(retry)['marker_readback'])
        self.assertFalse(confirm(s)['verified'])
        self.assertFalse(confirm(retry.replace('sampled=1/1','sampled=0/1'))['verified'])
        from manet_var53c22b_log import check as timed
        rec=retry.replace(MARK,MARK+'\nmanet-gpu: c22b last_seen=384 first_late=0')
        self.assertTrue(timed(rec)['verified'])
        late=rec.replace('last_seen=384','last_seen=150').replace('first=192','first=384')
        self.assertFalse(timed(late)['verified'])
        self.assertTrue(timed(late.replace('first_late=0','first_late=1'))['first_observed_late'])
        self.assertFalse(timed(rec.replace('both=384','both=390'))['verified'])
        from manet_var53c22c_log import check as retired
        c=retry.replace(MARK,'c22c done=1 first=0x2201 last=5 timed=1').replace('first=192 both=384','retired=384')
        self.assertEqual(retired(c)['us']['retired'],20)
        from manet_var53c22d_log import check as nano
        d=c.replace('hz=19200000','hz=1000000000')
        self.assertEqual(nano(d)['us']['retired'],0.384)
        self.assertFalse(nano(c)['verified'])
        self.assertTrue(retired(c.replace('retired=384','retired=18446744073709010944'))['timing_invalid'])
        for key in ('timed=1','first=0x2201','retired=384','last=5'):
            self.assertFalse(retired(c.replace(key,'X'))['verified'])
        for key in ('slot=1','shown=2 sid','sid=6','base=6','capture=99','errors=0','marks=','pad=0','guards=0','hz=','first=192'):
            self.assertIn(key,s)
            self.assertFalse(check(s.replace(key,'X'))['verified'])
        self.assertFalse(check(s.replace('both=384','both=95'))['verified'])
        self.assertFalse(check(s.replace(pair,pair+pair))['verified'])
