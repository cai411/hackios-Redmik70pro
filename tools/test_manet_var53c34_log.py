import unittest
from manet_var53c34_log import plans

class PlanTest(unittest.TestCase):
    def test_crosscheck(self):
        frames={11:dict(sid=5,group=4,original=11)}
        s='manet-c30: plan=11 sid=5 group=4 mode=3 cached=0 workers=4 stride=5760 setup_us=1\nmanet-c28: frame=11 scaled=1 filter=1 upper=0 base_us=15000 over_us=0 copy_us=5000 total_us=20000'
        self.assertEqual(plans(s,frames)[11]['mode'],3)
        for old,new in [('sid=5','sid=6'),('group=4','group=3'),('workers=4','workers=0'),
                        ('mode=3','mode=2'),('cached=0','cached=1'),('copy_us=5000','copy_us=0')]:
            self.assertIsNone(plans(s.replace(old,new),frames))
        self.assertIsNone(plans(s+'\n'+s,frames))
