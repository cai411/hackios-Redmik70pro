import unittest
from manet_var53c37_log import check

class Batch37(unittest.TestCase):
    def test_counts(self):
        s="""manet-c30: hid37 raw=9 merged=2 wake=3 passed=4 max=5 late=1 sum=2400000 peak=1800000
goodix: input stop ms=285001 valid=10 bad=0 down=2 move=5 up=2 timeout=0
"""
        i=check(s+s)['input']
        self.assertTrue(i['balanced'])
        self.assertEqual(i['raw_peak_ms'],75)
        for a,b in [('merged=2','merged=1'),('move=5','move=6'),('max=5','max=17')]:
            self.assertFalse(check(s.replace(a,b))['input']['balanced'])
    def test_groups(self):
        s='cpu37 n=0 frame=110 workers=1 moves=1 changed=1 base=3100 total=3500 interval=4000'
        self.assertEqual(check(s)['workers_ms'][1]['total']['median'],3.5)
        with self.assertRaises(ValueError):
            check(s.replace('workers=1','workers=4'))
