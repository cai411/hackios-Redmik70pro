import unittest
from manet_z60_pacing import pacing

SAMPLE="""manet-z60: wake=1 asked=2 early=1 requested_us=3456
manet-z60: row_profile=0 chain_copy=0
manet-z60: hook=1 tx=1 touches=3 flushes=2 slow=0
manet-z60: event=0 start=900 end=1100 begin=1102 done=1520
manet-z60: event=1 start=1800 end=2100 begin=0 done=0
manet-z60: event=2 start=18000 end=19000 begin=19010 done=20600
"""

class Timings(unittest.TestCase):
    def test_wrap(self):
        def log(first,last):
            header=SAMPLE[:SAMPLE.index('manet-z60: event')].replace('touches=3',f'touches={last}').replace('flushes=2','flushes=0')
            return header+''.join(f'manet-z60: event={i} start={i*100} end={i*100+40} begin=0 done=0\n'
                                  for i in range(first,last))
        phase=dict(held=dict(start_us=15000,stop_us=19000))
        self.assertFalse(pacing(log(96,128),phase,{})['held']['complete'])
        held=pacing(log(136,200),phase,{},ring=True)['held']
        self.assertTrue(held['complete'])
        self.assertEqual(held['events'],40)
        self.assertEqual(held['event_us'],1600)
        self.assertIn('error',pacing(log(137,200),phase,{},ring=True))

    def test_overlap(self):
        p=pacing(SAMPLE,dict(held=dict(start_us=1000,stop_us=20000)),
                 dict(gaps=[dict(offset=300,gap=700,frame=12)]))
        self.assertEqual(p['held'],dict(events=2,flushes=2,first_start_us=800,
            complete=True,event_us=1400,flush_us=1408))
        self.assertEqual(p['before_begin'],[dict(frame=12,gap_us=700,event_us=200,flush_us=220)])

    def test_corruption(self):
        for s in (SAMPLE+SAMPLE, SAMPLE.replace('event=1','event=3'),
                  SAMPLE.replace('end=2100','end=1700'),SAMPLE.replace('early=1','early=4'),
                  SAMPLE.replace('done=20600','done=0'),SAMPLE.replace('begin=19010','begin=1110')):
            self.assertIn('error',pacing(s,{},{}))
