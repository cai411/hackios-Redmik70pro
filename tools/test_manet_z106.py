"""Offline checks for z106 coverage, attribution and isolated startup."""
from unittest import TestCase, main
from unittest.mock import patch
import manet_z106_session as session
from manet_z96_pacing import gaps,bands
from manet_z97_pacing import regions


class PanelTest(TestCase):
    def test_sampler_totals(self):
        from manet_z106_audit import samples
        rows=[f'manet-z16d: row 8 {k} 0 3 60 7 0 5 40 10240 3328 3 9' for k in (1,2)]
        self.assertEqual(samples(rows)['kind1']['fallback'],13)
        for broken in (rows[:1],rows+rows[:1],
                       [rows[0].replace('10240','10239'),rows[1]],
                       [rows[0].replace('3328','3329'),rows[1]],
                       [rows[0].replace('60','61'),rows[1]]):
            with self.assertRaises(ValueError):samples(broken)

    def test_input_cadence(self):
        from manet_z106_audit import moves
        trace=dict(errors=[],touch=dict(timing_verified=True),pan80=dict(end=10),
                   timing=dict(phases={'8':dict(held=dict(start_us=5,stop_us=90000))},
                               rows=[dict(fence=1,begin=20,end=45,pixels=1200000),
                                     dict(fence=1,begin=50,end=65,pixels=500),
                                     dict(fence=2,begin=70,end=60000,pixels=1000000)]),
                   moves59=[[0,10,11,13,15],[1,40,41,48,50]],move_times59=dict(count=2))
        m=moves(trace)
        self.assertEqual((m['count'],m['post_median_us'],m['before_first_large'],m['over33']),(2,30,1,1))
        trace['moves59'][1][1]=10
        with self.assertRaises(ValueError):moves(trace)

    def test_pack_counters(self):
        from manet_z106_audit import audit
        lines=['manet-z106: eligible=70 repeated=15 deferred=125 selected=1 age=50000 miss=10',
               'manet-z106c: copy1=29 copy2=61 checks=64 bad=0',
               'manet-z106b: groups=5 spans=100 blank=15000 covered=16384']
        lines += [f'manet-z106t: band={b} checked=20 used=50 stale=4' for b in range(3)]
        slots=dict(hits=dict(uses0=150,px0=38400),audits=[dict(checked=60,stale=12)],
                   strips=dict(first0=76,end0=333,paired=0))
        row=dict(kind=1,n=256,dx=65536,x=255*65536+32768,w=623,h=1346,rows=256)
        data=dict(focus95=dict(slots=[row],selection=dict(grid=14)),
                  layers_z106=dict(trace101=dict(attempts=[dict(covered=16384,blank=15000)])))
        self.assertEqual(audit(lines,data,slots)['workers106']['spans'],100)
        for old,new in [('covered=16384','covered=17000'),('groups=5','groups=0'),
                        ('checks=64','checks=63'),('bad=0','bad=1'),
                        ('used=50','used=51'),('stale=4','stale=3'),
                        ('checked=20','checked=19'),('selected=1','selected=0')]:
            with self.subTest(old=old),self.assertRaises(ValueError):
                audit([s.replace(old,new) for s in lines],data,slots)
        for key,val in [('kind',3),('n',255),('dx',65537),('x',16744449),('w',511),('h',844)]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                audit(lines,dict(data,focus95=dict(slots=[dict(row,**{key:val})],selection=dict(grid=14))),slots)
        fallback=[s.replace('selected=1 age=50000 miss=10','selected=0 age=100000 miss=0')
                  .replace('checked=20 used=50 stale=4','checked=0 used=0 stale=0') for s in lines]
        self.assertFalse(audit(fallback,data,slots)['admission106']['selected'])
        fallback[0]=fallback[0].replace('100000','99999')
        with self.assertRaises(ValueError):audit(fallback,data,slots)

    def test_admission(self):
        from manet_z105_audit import audit
        markers=['manet-z105: held=1 probes=5 deferred=12 compact=1 pair=0 age=38440',
                 'manet-z105m: extra94=9 hits94=7 extra95=20 hits95=17',
                 'manet-z105c: tried=1 done=1 us=318']
        tex=dict(n=200,kind=2,h=220,w=200,x=32768,dx=65536)
        control=dict(outside_drag=True,views=3,loaded=3,elapsed=20000)
        mx=dict(matrix=dict(trials=21,hits=18,bad=0))
        data=dict(control79=control,focus94=mx,focus95=dict(mx,slots=[dict(n=621,h=1792),tex]))
        slots=dict(strips=dict(paired=0,first0=24,end0=366,first1=0))
        self.assertEqual(audit(markers,data,slots)['admission']['compact'],1)
        for old,new in [('38440','33333'),('held=1','held=0'),('hits94=7','hits94=10'),
                        ('tried=1','tried=0'),('us=318','us=20001'),('probes=5','probes=0')]:
            with self.subTest(old=old),self.assertRaises(ValueError):
                audit([m.replace(old,new) for m in markers],data,slots)
        tex['dx']+=1
        with self.assertRaises(ValueError):audit(markers,data,slots)
        data['focus95']['slots'][1]=data['focus95']['slots'][0]
        slots['strips']['paired']=1
        markers[0]='manet-z105: held=1 probes=0 deferred=1 compact=0 pair=1 age=199999'
        with self.assertRaises(ValueError):audit(markers,data,slots)
        markers[0]=markers[0].replace('199999','200000')
        self.assertEqual(audit(markers,data,slots)['admission']['pair'],1)

    def test_resume_audit(self):
        from manet_z104_audit import audit
        marker='manet-z104: slow=1 first=3 delay=120000 early=1 down=0 blocked=3 stops=1'
        jobs=[dict(job=1,prep=100,queue=110,w=256,h=128,us=26299,end=26499,g=1),
              dict(job=2,prep=145000,queue=0,w=816,h=11,us=1000,end=146000,g=1),
              dict(job=3,prep=146500,queue=146510,w=256,h=128,us=1350,end=147910,g=1)]
        trace=dict(errors=[],jobs=jobs)
        self.assertEqual(audit([marker],trace)['first'],3)
        for old,new in [('120000','119999'),('120000','120002'),('first=3','first=2'),
                        ('early=1','early=2'),('slow=1','slow=2'),('stops=1','stops=2')]:
            with self.subTest(old=old,new=new),self.assertRaises(ValueError):
                audit([marker.replace(old,new)],trace)

    def test_shifted(self):
        from manet_z102_trace import projection103
        phases={p:dict(joined=5,rect=4,irregular=1) for p in '468'}
        logs=['manet-z103c: batches=3 rows=20 reuse=300']
        logs.extend(f'manet-z103: p={p} joined=5 shift=4 clip=2 shape=0 x=1 y=0 missing=0 translated=4' for p in '468')
        self.assertEqual(projection103(logs,phases)['4']['translated'],4)
        for old,new in [('rows=20','rows=1'),('translated=4','translated=5'),('x=1','x=0'),('x=1','x=2')]:
            with self.subTest(old=old),self.assertRaises(ValueError):
                projection103([s.replace(old,new) for s in logs],phases)

    def test_whole_rectangles(self):
        from manet_z102_trace import coverage
        upstream={p:dict(jobs=2,mixed=81600,applied=85000) for p in '468'}
        lines=[]
        for p in upstream:
            lines.extend([
                f'manet-z102: p={p} jobs=2 joined=2 rect=1 all_gpu=1 used=82800 mixed=80000 short=900 unhandled=0 irregular=1',
                f'manet-z102b: p={p} task=9 draw=321 x=0 y=14 w=828 h=100 pixels=82800 blend=80000'])
        self.assertEqual(coverage(lines,upstream)['8']['best']['pixels'],82800)
        for old,new in [('y=14','y=1693'),('all_gpu=1','all_gpu=0'),
                        ('short=900','short=90000'),('irregular=1','irregular=0'),
                        ('82800','82799'),('blend=80000','blend=79999')]:
            with self.subTest(old=old),self.assertRaises(ValueError):
                coverage([s.replace(old,new) for s in lines],upstream)
        with self.assertRaises(ValueError):coverage(lines[:-1],upstream)
        with self.assertRaises(ValueError):coverage(lines+lines[:1],upstream)

    def test_direct_is_not_a_gpu_job(self):
        from manet_z101_trace import attempts, AREA
        layer=dict(armed=1,empty=0,peak=AREA,applied=0,submitted=0,mixed=0,stale=0,replay=0)
        lines=['manet-z101: direct=1',
               f'manet-z101r: i=0 task=1 poly=2 reason=1 covered={AREA} overlap=0 clear={AREA} opaque=0 blank=0 other=0 external=0',
               'manet-z101t: i=0 start=121234567891 join=3 held=4 issue=0 replay=0 elapsed=4']
        self.assertEqual(attempts(lines,layer)['attempts'][0]['outcome'],'direct')
        for bad in [lines[:-1],lines+lines[-1:], [s.replace('overlap=0','overlap=1') for s in lines]]:
            with self.assertRaises(ValueError):attempts(bad,layer)
        with self.assertRaises(ValueError):attempts(lines,dict(layer,submitted=1))

    def test_dual(self):
        lines=['manet-z96: shifted=0 gained=0 outside=20 phase=7 hit0=3 uses0=2 px0=1242 hit1=21 uses1=3 px1=1863',
               'manet-z97: paired=1 distinct=320 rejected=2 source=0 first0=160 end0=500 first1=480 end1=820',
               'manet-z97p: blocked=3 peak=2700']
        slot=dict(kind=1,n=621,w=828,h=1792,x=43690,dx=87381)
        d=dict(samplers78={'8':dict(texture=dict(uses=5,px=3105,submitted=2))},
               current76={'8':dict(peak=2200)},
               focus95=dict(selection=dict(grid=27),slots=[slot,slot.copy()]))
        self.assertEqual(regions(lines,d)['strips']['distinct'],320)
        for a,b in [('distinct=320','distinct=321'),('peak=2700','peak=2199'),
                    ('first1=480','first1=420'),('paired=1','paired=0')]:
            with self.subTest(a=a),self.assertRaises(ValueError):
                regions([s.replace(a,b) for s in lines],d)
        d['focus95']['slots'][1]['dx']+=1
        with self.assertRaises(ValueError):regions(lines,d)
    def test_bands(self):
        row='manet-z96: shifted=1 gained=203 outside=20 phase=7 hit0=3 uses0=2 px0=1242 hit1=21 uses1=3 px1=768'
        t=dict(uses=5,px=2010,submitted=2)
        a=dict(grid=27)
        self.assertEqual(bands([row],t,a)['gained'],203)
        for k in ['outside=20','uses1=3','shifted=1','hit0=3','px1=768']:
            with self.subTest(k=k),self.assertRaises(ValueError):
                bands([row.replace(k,k.split('=')[0]+'=0')],t,a)
    def test_gaps(self):
        d=gaps([0,16667,50000,83334,133334,183335])
        self.assertEqual((d['n'],d['over33'],d['over50'],d['peak']),(5,3,1,50001))
        with self.assertRaises(ValueError):gaps([18200,16000])
        self.assertIsNone(gaps([1])['median'])
    def test_wiring(self):
        with patch.object(session,'verify'),patch.object(session.runpy,'run_path') as lookup:
            calls=[]
            lookup.return_value={'run_image':lambda *a,**kw:calls.append((a,kw))}
            session.run(offline=True)
            self.assertEqual(len(calls),1)
            a,kw=calls[0]
            self.assertEqual(a[0],'var53c37z106-auto')
            self.assertIs(kw['verify_only'],True)
            self.assertEqual(a[3],session.INPUTS/'system.apfs')
            self.assertEqual(session.VARIANTS[a[0]]+6,236)
        for file in ['container-run.py','var49t-liveact.py','manet_z20e_compare.py','manet_z80_review.py']:
            source=(session.TOOLS/file).read_text(encoding='utf8')
            compile(source,file,'exec')
            if file=='container-run.py':
                self.assertIn('import manet_z106_session as early24',source)
                self.assertIn("if variant=='var53c37z106-auto':",source)
                self.assertIn('"var53c37z106-auto"',source)
                for line in source.splitlines():
                    if '"var53c37z105"' in line:self.assertIn('"var53c37z106"',line)
            else:
                self.assertIn('z106',source)
                for line in source.splitlines():
                    if "'z105'" in line or 'var53c37z105' in line or 'z104|z105' in line:
                        self.assertIn('z106',line)
                if file=='manet_z80_review.py':
                    self.assertIn("data['projection103']=projection103(lines,data['coverage102'])",source)

if __name__=='__main__':
    main()
