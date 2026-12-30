import unittest
from manet_z22a_profile import analyze,markdown

def fixture():
    lines=['manet-c30: CA22 k submitted=2 done=2 timeout=1 pixels=423936',
           'manet-ca22a: sent=2 done=1 failed=1 errno=16 seq=1 pixels=211968 slow=1 worst=41000']
    for g in range(3):
        if g==1:
            lines.extend(['manet-ca22a: g=1 seen=30 px=24840 full=30 crop=0 busy=1 invalid=1 validpx=23184 closed=0 delayed=10 attempt=3 refused=1 sent=2 failed=1',
              'manet-ca22a: used=1 audit=4 bad=0 peak=2 first=6 copy=2 reuse=4 apx=3312 fpx=4968 cpx=1656 rpx=3312 stale=1 miss=2 other=10',
              'manet-ca22a: plan=1 width=0 origin=0 extent=0 coord=1 height=0 line=0 abi=0 stage=210 io=41400',
              'manet-z16d: row 8 0 5 6 14 2 0 2 12 9936 0 13 5'])
        else:
            lines.extend([f'manet-ca22a: g={g} seen=0 px=0 full=0 crop=0 busy=0 invalid=0 validpx=0 closed=0 delayed=0 attempt=0 refused=0 sent=0 failed=0',
               f'manet-ca22a: used={g} audit=0 bad=0 peak=0 first=0 copy=0 reuse=0 apx=0 fpx=0 cpx=0 rpx=0 stale=0 miss=0 other=0',
               f'manet-ca22a: plan={g} width=0 origin=0 extent=0 coord=0 height=0 line=0 abi=0 stage=0 io=0'])
    return '\n'.join(lines)

def prefetch_fixture():
    # Five synthetic projections. The client only logs the first four step
    # examples. Include independent mock CPU and kernel counters so the test
    # can be run without hardware or any generated files.
    empty=[s for s in fixture().splitlines() if s.startswith((
        'manet-ca22a: g=0 ', 'manet-ca22a: g=2 ', 'manet-ca22a: used=0 ',
        'manet-ca22a: used=2 ', 'manet-ca22a: plan=0 ', 'manet-ca22a: plan=2 '))]
    lines=[
        'manet-ca22c: sent=5 learning=50 pending=1530 hit=2624 outside=2576 rows=768',
        'manet-ca22c: sample=0 dx=30433 dy=30520 y=-606746 span=12 top=168 rows=768',
        'manet-ca22c: sample=1 dx=30798 dy=30887 y=-930119 span=12 top=165 rows=768',
        'manet-ca22c: sample=2 dx=30298 dy=30298 y=-487775 span=12 top=168 rows=768',
        'manet-ca22c: sample=3 dx=30781 dy=30693 y=-917261 span=12 top=164 rows=768',
        'manet-ca22a: g=1 seen=6785 px=5617980 full=6785 crop=0 busy=0 invalid=0 validpx=5617980 closed=2676 delayed=1580 attempt=5 refused=0 sent=5 failed=0',
        'manet-ca22a: used=1 audit=57 bad=0 peak=2 first=2467 copy=0 reuse=0 apx=47196 fpx=1988900 cpx=0 rpx=0 stale=100 miss=2576 other=1585',
        'manet-ca22a: plan=1 width=0 origin=0 extent=0 coord=0 height=0 line=0 abi=0 stage=5 io=5',
        'manet-ca22b: edge0=0 edge1=53776 edge2=0',
        'manet-ca22a: sent=5 done=5 failed=0 errno=0 seq=5 pixels=3179520 slow=0 worst=1',
        'manet-c30: CA22 k submitted=5 done=5 timeout=0 pixels=3179520',
        f'manet-z16d: row 8 0 5 6 4261 0 0 0 4261 {4261*828} 0 0 0']
    return '\n'.join(lines+empty)


class Prefetch(unittest.TestCase):
    def test_no_jobs(self):
        lines=[s for s in prefetch_fixture().splitlines()
               if s.startswith(('manet-ca22a: g=0 ', 'manet-ca22a: used=0 ', 'manet-ca22a: plan=0 '))]
        empty=[s.replace('=0 ',f'={g} ',1) for g in range(3) for s in lines]
        main='\n'.join(empty+[
            'manet-ca22a: sent=0 done=0 failed=0 errno=0 seq=0 pixels=0 slow=0 worst=0',
            'manet-ca22b: edge0=0 edge1=0 edge2=0',
            'manet-ca22c: sent=0 learning=0 pending=0 hit=0 outside=0 rows=768',
            'manet-c30: CA22 k submitted=0 done=0 timeout=0 pixels=0'])
        p=analyze(main)
        self.assertEqual(p['errors'],[])
        self.assertEqual(p['prefetch']['examples'],[])
        self.assertFalse(p['observed_sampling'])
        self.assertTrue(analyze(main.replace('pending=0','pending=1'))['errors'])

    def test_host_pattern(self):
        text=prefetch_fixture().replace('\n','\r\n')
        p=analyze(text)
        self.assertEqual(p['errors'],[])
        self.assertTrue(p['observed_sampling'])
        a=p['prefetch']
        self.assertEqual(len(a['examples']),4)
        self.assertEqual(a['examples'][0]['y'],-606746)
        self.assertEqual(a['hit'],2524+100)
        self.assertEqual(p['groups'][1]['returned_on_submit'],0)
        self.assertEqual(p['gpu_first_pixels'],1988900)
        self.assertEqual(p['groups'][1]['cpu_sampling_px'],4261*828+53776+47196)
        self.assertIn('1,530','\n'.join(markdown(p)))
        self.assertIsNone(analyze(fixture())['prefetch'])

    def test_signed_sample_boundaries(self):
        text=prefetch_fixture().replace('top=168','top=-1').replace('span=12','span=24')
        self.assertEqual(analyze(text)['errors'],[])
        with self.assertRaises(ValueError):
            analyze(text.replace('span=24','span=-24'))

    def test_missing_or_duplicated(self):
        lines=prefetch_fixture().splitlines()
        for missing in [0,1,3]:
            with self.subTest(missing=missing),self.assertRaises(ValueError):
                analyze('\n'.join(lines[:missing]+lines[missing+1:]))
        for extra in [lines[0],lines[1],lines[1].replace('sample=0','sample=4'),'manet-ca22c: unfinished']:
            with self.subTest(extra=extra),self.assertRaises(ValueError):
                analyze('\n'.join(lines+[extra]))
        with self.assertRaises(ValueError):
            analyze(prefetch_fixture().replace('sample=1','sample=0'))

    def test_inconsistent_counts(self):
        for before,after in [('hit=2624','hit=2524'),('outside=2576','outside=2575'),
                             ('pending=1530','pending=1531'),('span=12','span=11'),
                             ('dy=30520','dy=39888'),('top=168','top=-2'),
                             ('sent=5 learning','sent=6 learning'),('rows=768','rows=769'),
                             ('pixels=3179520','pixels=3180348'),('edge1=53776','edge1=53775')]:
            p=analyze(prefetch_fixture().replace(before,after))
            self.assertTrue(p['errors'],before)
            self.assertFalse(p['observed_sampling'],before)

class Stripes(unittest.TestCase):
    def test_cpu_suffix(self):
        line='\nmanet-ca22b: edge0=0 edge1=78 edge2=0'
        mixed=fixture().replace('fpx=4968','fpx=4890')
        self.assertTrue(analyze(mixed)['errors'])
        p=analyze(mixed+line)
        self.assertEqual([],p['errors'])
        self.assertEqual(78,p['cpu_edge_pixels'])
        self.assertEqual(4890,p['gpu_first_pixels'])
        self.assertEqual(828*18+78,p['groups'][1]['cpu_sampling_px'])
        self.assertTrue(analyze(fixture()+line)['errors'])

    def test_late(self):
        p=analyze(fixture())
        self.assertEqual([],p['errors'])
        self.assertEqual(4968,p['gpu_first_pixels'])
        self.assertEqual(15,p['groups'][1]['ready'])
        self.assertEqual(1,p['groups'][1]['returned_on_submit'])
        self.assertEqual(828*18,p['groups'][1]['cpu_sampling_px'])
        self.assertIn('20.00%', '\n'.join(markdown(p)))
        self.assertTrue(p['observed_sampling'])

    def test_missing(self):
        s=fixture()
        for body in (s+'\n'+s,s.replace('g=0','g=9'),s.replace('peak=2','x=2')):
            with self.assertRaises(ValueError):analyze(body)

    def test_inconsistent(self):
        for a,b in [('timeout=1','timeout=3'), ('peak=2','peak=4'),('bad=0','bad=1'),
                    ('fpx=4968','fpx=4967'), ('coord=1','coord=0'),('9936','9937'),
                    ('seq=1','seq=3'),('attempt=3','attempt=4'),('done=2','done=0'),
                    ('other=10','other=11'),('delayed=10','delayed=9'),('validpx=23184','validpx=23185')]:
            p=analyze(fixture().replace(a,b))
            self.assertFalse(p['observed_sampling'],a)
            self.assertTrue(p['errors'],a)

if __name__=='__main__':unittest.main()
