import copy
import unittest
from manet_var53c37z16_log import baseline
import manet_var53c37z16e_log as e
from test_manet_var53c37z16d_log import TRACE, REPORT, GPU
import manet_var53c37z16d_log as prev
import manet_z16d_waits as old


class CheckE(unittest.TestCase):
    def test_length(self):
        trace=TRACE.replace(' 0 0 1 36 32 0 25 3 99 22',' 0 5 6 36 32 0 25 3 2484 828')
        trace=trace.replace(' 1 22 1 22 17',' 1 828 1 828 17')
        r=e.rows(trace)
        self.assertTrue(r['verified'] and r['long_used'])
        self.assertEqual(r['long_rows']['down']['pixels'],4968)
        self.assertFalse(prev.rows(trace)['verified'])
        for a,b in [('0 5 6','0 4 6'),('0 5 6','0 5 7'),('2484','3090'),('2484','1520')]:
            self.assertFalse(e.rows(trace.replace(a,b,1))['verified'])
        self.assertFalse(e.rows(TRACE)['long_used'])

    def test_counters(self):
        batch=e.batches(GPU,REPORT)
        text=('manet-z16e: io idle=1 invalid=0 busy=0 order=0 accepted=3 missing=1 split=1\n'
              'manet-z16e: poll=11 probes=9 valid=5 failed=1 first=16 last=16 reads=4 rxerr=0 thread=0 state=0\n')
        self.assertTrue(e.transport(text,batch)['verified'])
        for a,b in [('rxerr=0','rxerr=2'),('accepted=3','accepted=2'),('valid=5','valid=4'),
                    ('state=0','state=4'),('missing=1','missing=0'),('split=1','split=2'),
                    ('probes=9','probes=4'),('first=16','first=0')]:
            self.assertFalse(e.transport(text.replace(a,b),batch)['verified'],a)
        self.assertFalse(e.transport(text+text,batch)['verified'])

    def test_link(self):
        t='manet-z16e: link start=11 first=12 last=21 ticks=7 peak=2 end=22\n'
        info={'phases':{'2':{'event':{'end':10},'from_dispatch_end':{}},
                        '3':{'event':{'end':20}},'4':{'event':{'posted':29}}}}
        self.assertTrue(e.first_gesture(t,info)['verified'])
        for broken in [t+t,'',t.replace('end=22','end=30'),t.replace('ticks=7','ticks=0'),
                       t.replace('first=12','first=21')]:
            self.assertFalse(e.first_gesture(broken,info)['verified'])

    def test_time(self):
        t=''.join(f'manet-z16d: T {p} 0 12 10 11 12 12 13 14\n'
                  f'manet-z16d: timers p={p} tid=12 kept=1 other=0 lost=0\n'
                  for p in (2,3,5,7,9))
        self.assertTrue(e.timing.wake_trace(t,12,[])[2])
        self.assertFalse(e.timing.wake_trace(t.replace('lost=0','lost=1',1),12,[])[2])
        self.assertFalse(old.wake_trace(t,12,[])[2])

    def test_joint(self):
        old,d=baseline(),e.reference()
        self.assertEqual(d['gestures']['fps'],31.96)
        self.assertEqual(d['down']['fps'],23.351)
        good=copy.deepcopy(d)
        for k in ['gestures','down']:
            good[k].update(fps=50,slow_fraction=.01)
            good[k]['dt_us']['p95']=15000
        self.assertTrue(all(e.performance(good,old,d).values()))
        for k in ['gestures','down']:
            for metric in ['fps','slow_fraction','dt_us']:
                for tag,ref in [('z15b',old),('z16d',d)]:
                    other=copy.deepcopy(good)
                    other[k][metric]=ref[k][metric]
                    self.assertFalse(e.performance(other,old,d)[tag],(tag,k,metric))


if __name__=='__main__':unittest.main()
