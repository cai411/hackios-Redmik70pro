import unittest
from test_manet_z22_coverage import body
from test_manet_z23_layers import MIXED, EMPTY
from manet_z23_coverage import summarize


def fixture(counters):
    return counters+'\n'+'\n'.join(line for line in body().splitlines() if line.startswith('manet-z16'))


class Coverage23(unittest.TestCase):
    def test_adoption(self):
        m = MIXED.replace('CA22 k submitted=1 done=1 timeout=0 pixels=828',
                          'CA22 k submitted=0 done=0 timeout=0 pixels=0').replace('seq=4','seq=3')
        a = summarize(fixture(m))
        b = summarize(fixture(EMPTY))
        self.assertEqual(a['total_min']-b['total_min'], 4096+1024+256+16384)
        self.assertEqual(a['groups'][1]['observed_min']-b['groups'][1]['observed_min'], 1024)
        self.assertEqual(a['fixed_width_pixels'], 256*(999+4+1+64))
        self.assertAlmostEqual(a['fresh_ceiling'],5120/a['total_min'])
        self.assertEqual(a['audit_pixels'],36864)

    def test_invalid(self):
        for m in [fixture(MIXED), fixture(EMPTY).replace('neon=905','neon=999'),
                  fixture(EMPTY).replace('rows=3','rows=4')]:
            with self.assertRaises(ValueError):
                summarize(m)
