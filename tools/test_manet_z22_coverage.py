import unittest
from manet_z22_coverage import summarize
from test_manet_z22a_profile import fixture

def body():
    return fixture()+'\n'+"""manet-z16d: row 0 5 0 3 10 3 0 3 7 1792 0 120 55
manet-z16d: row 9 1 0 2 5 1 0 0 0 0 488 250 300
manet-z16d: renderer=127 rows=3 misses=0
manet-z16f: op 8 3 1 20 2 0 1 12 204 6 200 345 0 0 0 0
manet-z16f: enabled=7 bins=1 rejects=0
manet-z16b: eligible=999 neon=905 bad=0 sent=2 recv=2 exact=2 reject=0 hits=92
"""

class Coverage(unittest.TestCase):
    def test_correct_denominator(self):
        p=summarize(body(),'z22a')
        # Trials in the 513-1024 bucket are counted at its lower bound.
        down=24840-2*(828-513)+204+16*(6+2)
        self.assertEqual(down,p['groups'][1]['min_operations'])
        total=down+256*10+64+488+999*256
        self.assertEqual(total,p['total_min_operations'])
        self.assertAlmostEqual(6*828/total,p['projection_fraction_ceiling'])

    def test_reject_truncation(self):
        for key,replace in [('bins=1','bins=2'),('rows=3','rows=4'),('enabled=7','enabled=3'),
                            ('neon=905','neon=980'),('rejects=0','rejects=1')]:
            with self.assertRaises(ValueError):summarize(body().replace(key,replace),'z22a')

if __name__=='__main__':unittest.main()
