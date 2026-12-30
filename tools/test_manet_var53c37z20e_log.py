import unittest
from manet_var53c37z20e_log import measure
from manet_z20e_compare import producer,inspect,report
from manet_z20_timing import summarize,write_view,timeline
from pathlib import Path
from tempfile import TemporaryDirectory

ROW='manet-c30: D31 8 30 11 1 1 14 14350 4608000 1 600 12200 13501 1111 143 2 16 0 54245143 0 16000 20300 4255 23 1111025 1114672 1130700'

class Compact(unittest.TestCase):
    @staticmethod
    def snapshot():
        rows=[]
        for p in range(2,10):
            t=100000+p*20000
            rows.append(f'manet-c30: D31 {p} {p+42} 11 1 1 {p} {14336+p} 4608000 '
                        f'1 600 2000 2560 450 143 0 16 0 54245143 0 3840 20000 16000 '
                        f'100 {t-15000} {t-4000} {t}')
        return rows+['manet-c30: D32 records=8 lost=0']
    def test_complete(self):
        d=measure('\n'.join(self.snapshot()))
        self.assertTrue(d['all_logged'])
        self.assertEqual(d['tail']['samples'],4)
        t=d['retained']
        self.assertEqual(t['samples'],8)
        self.assertEqual(t['confirmed_per_second'],50)
        self.assertEqual(t['over_budget'],8)
        self.assertEqual(t['over33'],0)
        self.assertEqual(t['before_begin_ms'],5)
        self.assertEqual(t['exposed_render_ms'],11)
        self.assertEqual(t['after_submit_ms'],4)
    def test_incomplete(self):
        rows=self.snapshot()
        text='\n'.join(rows)
        for s in (text.replace('lost=0','lost=1'),text.replace('records=8','records=7'),
                  text.replace(' 45 11 ',' 77 11 '), text.replace(' 16000 ',' 6000 '),
                  text.replace('D31 3 ','D31 2 '),text.replace(' 160000\n',' 162000\n'),
                  '\n'.join([rows[1],rows[0]]+rows[2:]),'\n'.join(rows[:-1])):
            self.assertFalse(measure(s)['all_logged'])
    def test_mixed_manual(self):
        manual=ROW.replace('D31 8','D31 0').replace('14 14350','901 15237')
        d=measure('\n'.join([manual,manual.replace(' 11 1 ',' 11 2 '),
                    'manet-c30: free31 jobs=1 elapsed=12000050 pos=459',
                    'manet-c30: live31 reset=1 drain=1 detached=1']))
        m=d['manual']
        self.assertTrue(m['job_count_ok'] and m['sequence'] and m['detached'])
        self.assertEqual(m['unconfirmed'],1)
        self.assertEqual(m['duplicates'],0)
        self.assertEqual(m['read_pairs'],16)
        self.assertFalse(measure(manual.replace(' 13501 ',' 1000 '))['manual']['verified'])
    def test_sampled_producer(self):
        who=('manet-c30: ownerT tid=580 end=1 kernel=0 proc=backboardd '
             'name=com.apple.coreanimation.display.primary\n')
        slow=('manet-c30: endR id=48 tid=580 same=1 gap=55440 runnable=48274 cpu=47919 '
              'usr=46682 core=4 wait=4429 from=0 hint=0 irq=1 result=1 precise=1\n')
        result=producer(who+slow+slow)
        self.assertEqual(result['samples'],1)
        self.assertEqual(result['ready_us'],355)
        self.assertEqual(result['off_us'],7166)
        for old,new in (('tid=580','tid=582'),('same=1','same=0'),('precise=1','precise=0'),
                        ('usr=46682','usr=48000')):
            self.assertEqual(producer(who+slow.replace(old,new))['samples'],0)
        self.assertEqual(producer(who+slow+slow.replace('cpu=47919','cpu=47918'))['samples'],0)
    def test_report_ignores_replayed_records(self):
        text='\n'.join(self.snapshot())
        with TemporaryDirectory() as t:
            path=Path(t)/'sample.log'
            path.write_text(text+'\n--- kept lines (dtouch, hakios26, exec), again ---\n'+text+
                            '\n--- end of kept lines ---\n',encoding='utf8')
            data=inspect(path)
            self.assertTrue(data['all_logged'] and data['tail_comparable'])
            self.assertEqual(data['retained']['samples'],8)
            self.assertIsNone(data['device_frames_per_second'])
            self.assertIn('50.00',report({'test':data}))
            path.write_text(ROW,encoding='utf8')
            self.assertFalse(inspect(path)['tail_comparable'])
    def test_fence_interval_and_touch(self):
        rows=self.snapshot()+['manet-z16k: retired=9 fence=14345 surface=11 complete=1',
                              'manet-c30: stopV completed=9 head=584 safe=1']
        for p in range(2,10):
            at=100000+p*20000-17000
            rows.append(f'manet-z16d: hid p={p} posted={at} read={at+3} start={at+4} end={at+9}')
        with TemporaryDirectory() as folder:
            source=Path(folder)/'test.log'
            dest=source.with_suffix('.html')
            text='\n'.join(rows)
            source.write_text(text,encoding='utf8')
            data=inspect(source)
            t=data['timing']
            self.assertEqual(t['phases'][2]['hid_us'],9)
            self.assertEqual(t['phases'][2]['next_update_us'],17000)
            self.assertEqual(t['all']['pairs'],7)
            self.assertEqual(t['all']['peak_us'],20000)
            self.assertIsNone(t['phases'][2]['peak_us'])
            self.assertTrue(write_view(dest,dict(z20f=data)))
            self.assertNotIn('/*TRACE_DATA*/',dest.read_text(encoding='utf8'))
            for a,b in [('surface=11','surface=16'),('safe=1','safe=0'),
                        (' 5 14341 ',' 7 14343 '),('lost=0','lost=1')]:
                source.write_text(text.replace(a,b),encoding='utf8')
                self.assertNotIn('rows',inspect(source)['timing'])
    def test_skip_repeats(self):
        t=[dict(dt=10000,end=i*10000,idle=200,frame=i,fence=n)
           for i,n in enumerate((0,9,0,0,10,0,11,0,0))]
        a=summarize(t)
        self.assertEqual(a['pairs'],2)
        self.assertEqual(a['peak_us'],30000)
        self.assertEqual(a['trailing_us'],20000)
        self.assertEqual(a['duration_us'],90000)
        self.assertIsNone(summarize(t[-2:])['trailing_us'])
        self.assertIsNone(summarize(t[-2:])['peak_us'])
    def test_distinct_retirement_receipt_review(self):
        status='manet-z16u: status=4 state=2 jobs=9 fence=14345 surface=11'
        rows='\n'.join(self.snapshot())
        text=status+'\n'+rows
        def parse(raw,review=True):
            trace=[]
            d=measure(raw,trace=trace)
            d['retired']=[]
            return timeline(raw,d,trace,receipt_review=review)
        self.assertEqual(parse(text,False)['reason'],'final fence or surface')
        self.assertEqual(parse(text)['receipt'],dict(source='native_metal_receipt',
            jobs=9,fence=14345,surface=11,kernel_stop_logged=False))
        self.assertEqual(parse(text)['all']['confirmed'],8)
        for raw in (rows,rows+'\n'+status,status+'\n'+text,'prefix '+text,
                    text+'\nmanet-c30: stopV completed=9 head=584 safe=0',
                    text+'\nmanet-z16k: retired=9 fence=14345 surface=11 complete=0',
                    text+'\nmanet-z16k: retired=9',text+'\nmanet-c30: stopV',
                    text.replace('status=4','status=5'),text.replace('state=2','state=1'),
                    text.replace('jobs=9','jobs=8'),text.replace('fence=14345','fence=14346'),
                    text.replace('surface=11','surface=12'),text.replace(' 5 14341 ',' 7 14343 '),
                    text.replace('lost=0','lost=1'),text.replace(' 143 0 16 0 ',' 143 0 16 1 ')):
            with self.subTest(sample=raw[:65]):
                self.assertNotIn('rows',parse(raw))
    def test_valid(self):
        r=measure(ROW)
        self.assertEqual(r['tail']['gpu'],1)
        self.assertEqual(r['whole'],1)
        self.assertEqual(r['tail']['p95_ms'],20.3)
    def test_invalid(self):
        self.assertEqual(measure(ROW[:-7])['malformed'],1)
        self.assertEqual(measure(ROW.replace(' 14350 ',' 0 '))['tail']['gpu'],0)
    def test_separate_live(self):
        r=measure(ROW.replace('D31 8','D31 0').replace('14 14350','901 15237'))
        self.assertEqual(r['tail']['samples'],0)
        self.assertEqual(r['manual']['verified'],1)
        self.assertFalse(r['manual']['detached'])
