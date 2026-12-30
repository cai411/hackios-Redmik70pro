import unittest
from manet_var53c37v_log import trace
from manet_var53c37z4_log import onset, timing


class FirstFrame(unittest.TestCase):
    def test_prime_cannot_replace_active_frame(self):
        lines=[]
        for i in range(1,10):
            kick=i*10000
            lines.append(f'desk37 p={i} n={i} k=1 dt=10 done={i*10+5}\n'
                f'mixV n={i} f={i} sid=1 slot={(i-1)%2} fence={14336+i} bg={i} out={i} '
                f'changed=1 bad=0 guard=0 kick={kick} retired={kick+1000} ready={kick+2000}\n'
                f'showV n={i} f={i} sid=1 used={i} read=16 bad=0 take={i*10+3} done={i*10+5}\n')
        log=''.join(lines)+'stopV completed=9 head=4981 safe=1\n'
        self.assertFalse(trace(log,extended=True)['verified'])
        stream=trace(log,extended=True,allow_prime=True)
        self.assertTrue(stream['verified'])
        self.assertEqual(stream['prime_frames'],[1])
        self.assertEqual(stream['coverage']['used'],8)
        for broken in [log.replace('p=2 n=2','p=1 n=2'),log.replace('used=1','used=0'),
                       log+'desk37 p=2 n=10 k=0 dt=10 done=110\n']:
            self.assertFalse(trace(broken,extended=True,allow_prime=True)['verified'])

    stream={'coverage':dict(first_submit_frame=11,uncovered=[],recorded=1)}
    sample=('manet-z4: ready at=1000\n'
            'manet-z4: down ms=244005 due=244000 at=1500\n'
            'manet-z4: frame=11 start=1 submit=2 end=2 active=1 allowed=1 ready=1 now=1 req=1 sid=9 at=1600\n')

    def test_early(self):
        r=onset(self.sample*2,self.stream)
        self.assertTrue(r['verified'])
        self.assertEqual(r['lead_us'],500)

    def test_reject(self):
        for a,b in [('at=1000','at=1800'),('ready at','lost at'),('frame=11','frame=12'),
                    ('due=244000','due=243000'),('submit=2','submit=1')]:
            self.assertFalse(onset(self.sample.replace(a,b),self.stream)['verified'])
        self.assertFalse(onset(self.sample+'manet-z4: ready at=900\n',self.stream)['verified'])

    def test_boundary(self):
        missed=self.sample.replace('frame=11','frame=10').replace('req=1','req=0').replace('submit=2','submit=1')
        r=onset(self.sample+missed,self.stream)
        self.assertFalse(r['verified'])
        self.assertEqual(r['gaps'][0]['observation'],'phase_boundary')

    def test_timing(self):
        sample="desk37 p=8 n=99 k=1 dt=100000 gap=91000 total=8900 done=300000\n"
        d=timing(sample*2,dict(jobs={1:dict(f=99,kick=9000,retired=10000)}))
        self.assertEqual(d['downward']['slow'],1)
        self.assertEqual(d['all']['slow_gap_share'],.91)
        self.assertEqual(d['all']['gpu_us']['maximum'],1)
        self.assertFalse(d['first']['dt_us'])
