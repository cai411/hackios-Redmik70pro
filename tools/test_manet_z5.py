import unittest
from manet_var53c37z5_log import downward


class Downward(unittest.TestCase):
    first='desk37 p=7 n=6 k=1 dt=5 gap=2 total=3 id=6 begin=1 end=2 done=10\n'
    next='desk37 p=8 n=7 k=1 dt=60000 gap=59900 total=100 id=7 begin=8 end=59910 done=60010\n'
    end='endR id=7 tid=1 same=1 gap=60000 runnable=45000 cpu=41000 usr=40000 core=3 precise=1\n'

    def test_overlap(self):
        d=downward((self.first+self.next+self.end)*2)
        self.assertEqual(d['slow'],1)
        r=d['rows'][0]
        self.assertEqual((r['until_begin'],r['begin_end_after_prev']),(0,59900))
        self.assertEqual((r['off'],r['runnable_wait']),(15000,4000))

    def test_unknown(self):
        r=downward(self.next+self.end.replace('same=1','same=0'))['rows'][0]
        self.assertNotIn('user',r)
        self.assertNotIn('until_begin',r)
        with self.assertRaises(ValueError):
            downward(self.next+self.next.replace('total=100','total=101'))
