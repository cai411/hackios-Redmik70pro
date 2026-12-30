import unittest
from manet_var53c37z16_log import cadence, desktop, improved


def trace():
    text=['manet-z16u: commit api=1 queue=NMV2CommandQueue',
          'manet-z16k: armed queue=2 width=828 height=1792 atlas=384x56']
    jobs,shown={},{}
    for i,phase in enumerate((1,2,4,6,8),1):
        jobs[i]=dict(f=100+i,sid=i,fence=0x3800+i,bad=0,guard=0)
        shown[i]=dict(f=100+i,sid=i,used=i,read=16,bad=0)
        text.extend([f'manet-z16: put={i} f={100+i} sid={i} spans=2 cpu=0 first=1 use=1 reuse=1 delta=3 keep=45 clear=46',
                     f'manet-c30: desk37 p={phase} n={100+i} dt=16000 gap=13500 total=2500 done={i*16000}'])
    text+=['manet-z16k: retired=5 fence=14341 surface=5 complete=1',
           'manet-z16u: status=4 state=2 jobs=5 fence=14341 surface=5']
    return '\n'.join(text),dict(verified_z15b=True,stream_with_prime=dict(jobs=jobs,shown=shown,verified=True))


class Desktop(unittest.TestCase):
    def test_work_and_retirement(self):
        text,r=trace()
        d=desktop(text,r)
        self.assertTrue(d['verified'],d)
        self.assertEqual(d['active_changed_frames'],4)
        self.assertEqual(d['replaced_over_retained'],4)
        self.assertEqual(d['panel_samples'],80)

    def test_bad_evidence(self):
        t,r=trace()
        for a,b in [('fence=14341','fence=14340'),('api=1','api=0'),('use=1','use=0'),
                    ('read=16','read=0'),('sid=4','sid=3'),('delta=3','delta=0'),
                    ('spans=2','spans=449'),('first=1','first=32256'),('keep=45','keep=46'),
                    ('clear=46','clear=45'),('done=48000','done=40000')]:
            if a=='read=16':
                r['stream_with_prime']['shown'][3]['read']=0
                self.assertFalse(desktop(t,r)['verified'])
                r['stream_with_prime']['shown'][3]['read']=16
            else:
                self.assertIn(a,t)
                self.assertFalse(desktop(t.replace(a,b),r)['verified'],a)
        self.assertFalse(desktop(t.replace('delta=3','delta=0'),r)['verified'])
        self.assertFalse(desktop(t+t,r)['verified'])

    def test_frame_weighting(self):
        def profile(intervals):
            return cadence([dict(p=8,gap=x-1000,dt=x) for x in intervals])
        base=profile([20000,80000])
        self.assertEqual(base['down']['fps'],20)
        self.assertFalse(improved(profile([10000,85000]),base))
        self.assertFalse(improved(profile([18000,60000]),base))
        self.assertTrue(improved(profile([18000,40000]),base))
