import unittest
from manet_var53c37m_log import windows

lift = '[  1.000000]: manet-c30: auto37 up=2 ms=9 count=26\n'

def frame(n, time, px=80):
    return f'desk37 p=7 n={n} k=1 px={px} dt=50001 gap=41000 done={time}\n'


class Tail(unittest.TestCase):
    def test_bounds(self):
        s = lift + frame(1,2299999) + frame(2,2300000) + frame(3,3200000)
        r = windows(s+s)
        self.assertEqual((r['settle']['n'],r['tail7']['partial_late']), (1,1))

    def test_missing_and_conflict(self):
        self.assertEqual(windows(frame(2,2300000))['tail']['n'],0)
        with self.assertRaises(ValueError):
            windows(lift + frame(1,2300000) + frame(1,2300001))

    def test_forced_and_static(self):
        r = windows(lift+frame(120,2340000)+frame(121,2440000,0)+frame(122,2500000,4608000))
        self.assertEqual((r['tail']['partial'],r['tail']['unchanged']), (0,1))
