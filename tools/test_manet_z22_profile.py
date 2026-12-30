"""Regression checks against double counting an asynchronous CA response."""
import unittest
from manet_z22_profile import analyze

BODY="""manet-c30: CA22 k submitted=2 done=2 timeout=1 pixels=16560
manet-ca22: group=0 seen=0 wide=0 busy=0 invalid=0 waiting=0 ready=0 miss=0 stale=0 audit=0 bad=0 gpu=0 reuse=0 copy=0
manet-ca22: group=1 seen=30 wide=29 busy=1 invalid=1 waiting=9 ready=16 miss=1 stale=1 audit=4 bad=0 gpu=5 reuse=6 copy=1
manet-ca22: group=2 seen=0 wide=0 busy=0 invalid=0 waiting=0 ready=0 miss=0 stale=0 audit=0 bad=0 gpu=0 reuse=0 copy=0
manet-z16d: row 8 0 5 6 14 2 0 2 12 9936 0 121 42
manet-ca22: sent=2 done=1 failed=1 errno=16 seq=1 pixels=8280 peak=1 stage_us=80 io_us=47000
"""

class ProjectionCounters(unittest.TestCase):
    def test_late(self):
        r=analyze(BODY)
        self.assertEqual([],r['errors'])
        self.assertTrue(r['observed_sampling'])
        self.assertEqual(5*828,r['gpu_first_pixels'])
        self.assertEqual(6*828,r['reused_pixels'])
        self.assertEqual(4*828,r['audit_pixels'])
        self.assertEqual(17*828,r['groups'][1]['cpu_wide_pixels'])
        self.assertAlmostEqual(5/29,r['groups'][1]['gpu_first_fraction'])

    def test_empty(self):
        q=analyze(BODY.replace('gpu=5 reuse=6 copy=1','gpu=0 reuse=6 copy=6'))
        self.assertFalse(q['observed_sampling'])
        self.assertEqual([],q['errors'])

    def test_corrupt(self):
        for key,replacement in [('ready=16','ready=19'),('14 2 0 2 12','13 2 0 2 12'),
                                ('peak=1','peak=3'),('pixels=8280','pixels=4140'),
                                ('seq=1','seq=3'),('sent=2','sent=3'),
                                ('gpu=5 reuse=6','gpu=11 reuse=0')]:
            with self.subTest(key=key):
                r=analyze(BODY.replace(key,replacement))
                self.assertTrue(r['errors'])
                self.assertFalse(r['observed_sampling'])
    def test_missing_or_duplicate(self):
        for body in (BODY+BODY,BODY.replace('group=1','group=4'),BODY.split('manet-ca22: sent=')[0]):
            with self.assertRaises(ValueError):analyze(body)

if __name__=='__main__':unittest.main()
