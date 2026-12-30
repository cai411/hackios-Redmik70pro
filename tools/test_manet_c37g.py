import unittest
from manet_var53c37g_log import check
class Registration(unittest.TestCase):
    def test_partial(self):
        a="reg37 pid=69 n=1 type=3 list=-1 page=-1 usage=-1 props=0 errno=0 us=22 made=0 open=0 age=5000 queue=1\n"
        b=a.replace("n=1 type","n=2 type").replace("made=0 open=0","made=1 open=1")
        self.assertFalse(check(a)['reg_complete'])
        self.assertFalse(check(b)['reg_complete'])
        self.assertTrue(check(a+b+a+b)['reg_complete'])
        self.assertFalse(check(a+b.replace('made=1','made=0'))['reg_complete'])
    def test_delay(self):
        a=check("sched37 slept=2 late=1 peak=60000 sum=70000 queued=0 late=0 peak=0 sum=0")
        self.assertEqual(a['sleep']['mean_ms'],35)
        self.assertIsNone(a['queued']['mean_ms'])
