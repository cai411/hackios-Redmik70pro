import unittest
from manet_var53c37l_log import timing,check
class Commit(unittest.TestCase):
    def test_pairing(self):
        f="desk37 p=4 n=3 k=1 px=80 cmp=250 base=300 total=700 dt=80000 gap=79000 hold=10 q=250 prep=40 id=14 begin=30000 end=99000 done=100000\n"
        t="loop37 proc=sb n=12 wake=10000 pre=33000 done=54000 lost=0\n"
        a=timing(f+t+f+t)['horizontal']
        self.assertEqual((a['n'],a['late'],a['swap_majority'],a['sb']['long_overlap']),(1,1,1,1))
        self.assertEqual(a['long_swap']['median'],69)
        self.assertEqual(a['sb']['commit_window']['median'],21)
        self.assertEqual(timing(f.replace('begin=30000','begin=0'))['all']['matched'],0)
        self.assertRaises(ValueError,timing,f.replace('begin=30000','begin=99001'))

    def test_bursts(self):
        s="".join(f"focus37 ui={1-i%2} big=12 all=15 at={24000000*i}\n" for i in range(6))
        self.assertTrue(check(s+s)['focus_three'])
        self.assertEqual(check(s)['focus_ms'],[1000]*3)
        self.assertFalse(check(s.replace("big=12","big=10"))['focus_three'])
        self.assertFalse(check(s.splitlines()[0])['focus_three'])

    def test_release(self):
        mark="[  100.000000]: manet-c30: auto37 up=0 ms=999 count=26\n"
        def sample(n,us):
            t=100000000+us
            return f"desk37 p=3 n={n} k=1 px=80 cmp=250 base=300 total=700 dt=80000 gap=79000 hold=10 q=250 prep=40 id=14 begin={t-70000} end={t-1000} done={t}\n"
        s=mark+sample(1,299999)+sample(2,300000)+sample(3,1299999)+sample(4,1300000)
        self.assertEqual(timing(s)['coast']['n'],2)
        self.assertEqual(timing(s)['settle']['n'],3)
