"""The drag profile has its own evidence and cannot prove display timing."""
import unittest
from manet_z21b_profile import decode,markdown
from manet_z20_timing import held_windows

class TestDragTiming(unittest.TestCase):
    text=''.join(f'manet-z21b: drag {k} 6400 100 4800 144\n' for k in range(11)) + \
         'manet-z21b: totals 6 5 125 3 53 1\n'
    def profile(self,t):
        return decode(t,[6400]*11,10000)
    def test_timebase(self):
        d=self.profile(self.text)
        self.assertEqual(d['active_lanes'],5)
        self.assertTrue(d['packed'])
        self.assertEqual(d['operations'][0]['sample_mean_ns'],2000)
        self.assertAlmostEqual(d['operations'][0]['estimated_worker_ms'],12.8)
        self.assertEqual(d['operations'][0]['peak_us'],6)
        self.assertLess(d['operations'][0]['without_max_ms'],12.8)
        self.assertIn('颜色矩阵',''.join(markdown(dict(valid=True,**d))))
    def test_missing_sample(self):
        d=self.profile(self.text.replace('6 6400 100 4800 144','6 53 0 0 0'))
        self.assertIsNone(d['operations'][6]['estimated_worker_ms'])
    def test_invalid(self):
        for a,b in [('6 5 125','6 7 125'),('125 3','125 0'),('53 1','1025 1'),
                    ('53 1','53 2'),('drag 10','drag 9'),('drag 9','drag? 9'),
                    ('drag 0 6400','drag 0 6401'),('drag 6 6400','drag 6 10001'),
                    ('drag 6 6400','drag 6 52'),('100 4800','100 100'),('4800 144','4800 47'),
                    ('100 4800','0 4800'),('100 4800','1 4800')]:
            with self.subTest(a=a,b=b),self.assertRaises(ValueError):
                self.profile(self.text.replace(a,b))
        for text in ['',self.text*2,self.text+'manet-z21b: totals',self.text[20:]]:
            with self.assertRaises(ValueError):self.profile(text)

class TestHeldWindows(unittest.TestCase):
    events=[(p,n,n+1,n+2,n+3) for p,n in enumerate(range(100000,900000,100000),2)]
    def trace(self):
        return [dict(end=t,begin=t-1000,dt=10000,fence=not (t==130000))
                for t in range(100000,810000,10000)]
    def test_ends_and_duplicates(self):
        h=held_windows(self.trace(),self.events)
        self.assertEqual(list(h),[2,4,6,8])
        self.assertEqual(h[2]['updates'],9)
        self.assertEqual(h[2]['rate'],90)
        self.assertEqual(h[2]['carry_in'],1)
        self.assertEqual(h[2]['peak_gap_us'],20000)
        self.assertEqual(h[8]['updates'],10)
        self.assertEqual(h[8]['elapsed_us'],100000)
    def test_all_repeats(self):
        h=held_windows([dict(r,fence=False) for r in self.trace()],self.events)
        self.assertEqual(h[8]['rate'],0)
        self.assertEqual(h[8]['peak_gap_us'],100000)
        self.assertEqual(h[8]['over_2_periods'],1)
    def test_clipped_or_corrupted(self):
        self.assertEqual(list(held_windows(self.trace()[2:-1],self.events)),[4,6])
        for e in [self.events[1:],self.events[::-1],self.events*2,
                  self.events[:-1]+[(9,600000,600001,600002,600003)],
                  [(2,100000,99999,100000,100001)]+self.events[1:]]:
            self.assertFalse(held_windows(self.trace(),e))

if __name__=='__main__':unittest.main()
