import unittest
from manet_var53c36_log import check
LOG="""manet-c30: hid36 reader=1 qos=0 client_null=0 create_null=0 unopened=0 at=120
manet-c30: hid36 virtual_failures=0
manet-c30: hid36 up=2 virtual=1 samples=3 sum=2400000 peak=1500000 late=1 dispatch=2400
goodix: input stop ms=285000 valid=3 bad=0 down=1 move=1 up=1 timeout=0
"""
class Input36(unittest.TestCase):
    def test_duplicate_replay(self):
        r=check(LOG+LOG)
        self.assertTrue(r['delivered'])
        self.assertEqual(r['samples'],3)
        self.assertEqual(r['max_read_ms'],62.5)
        self.assertEqual(r['max_dispatch_ms'],0.1)
    def test_incomplete(self):
        for a,b in [('reader=1','reader=0'),('virtual=1','virtual=0'),('failures=0','failures=1'),
                    ('move=1','move=3'),('timeout=0','timeout=1'),('samples=3','samples=2'),('up=2','up=4')]:
            self.assertFalse(check(LOG.replace(a,b))['delivered'])
