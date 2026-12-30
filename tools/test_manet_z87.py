"""Offline checks for z87 coverage, attribution and isolated startup."""
from unittest import TestCase, main
from unittest.mock import patch
import manet_z87_session as session
from manet_cc_latency import focus87


class PanelTest(TestCase):
    compact='manet-z87c: compact=7 layouts=5 time=14000 hook=1 add=1 attach=12000'
    full=('manet-z87p: tested=6 armed=3 incomplete=1 busy=0 sent=2 whole=2 mixed=2967552 '
          'cpu=64 invalid=0 peak=1483776 rows=1792 scale_skip=0')
    data={'focus86':{'connection':{'ready':7,'prep':15000,'elapsed':13000}},
          'plane72':{'issued':3,'whole':2,'used':2967552}}
    def test_complete(self):
        result=focus87([self.compact,self.full],self.data)
        self.assertEqual(result['panel']['whole'],2)
    def test_partial(self):
        partial=('manet-z87p: tested=6 armed=3 incomplete=3 busy=0 sent=0 whole=0 mixed=0 '
                 'cpu=65536 invalid=0 peak=1483775 rows=1791 scale_skip=15')
        self.assertEqual(focus87([self.compact,partial],self.data)['panel']['whole'],0)
    def test_interleaved_driver(self):
        from manet_z20e_compare import separate_d31,primary,live_transcript
        path=session.DIST/'xnu-var53c37z87-auto-startup-ram2c-container-t236.log'
        if not path.exists():
            self.skipTest('z87 capture unavailable')
        stream=primary(live_transcript(path.read_bytes().decode('utf8','replace'))[0])
        split=separate_d31(stream)
        self.assertEqual(split,separate_d31(split))
        self.assertEqual(split.count('manet-c30: D31 '),466)
        self.assertIn('manet-z87p: tested=148 armed=6 incomplete=6',split)
        with self.assertRaises(ValueError):
            separate_d31(stream.replace('D32 records=466 lost=0','D32 records=466 lost=1'))
        with self.assertRaises(ValueError):
            separate_d31(stream.replace('D31 7 2119 ','D31 7 2118 ',1))
    def test_refusals(self):
        for field,bad in [('rows=1792','rows=1791'),('sent=2','sent=1'),('invalid=0','invalid=1'),
                          ('mixed=2967552','mixed=2967553'),('peak=1483776','peak=1483775'),
                          ('armed=3','armed=4'),('compact=7','compact=8'),('attach=12000','attach=13001')]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                focus87([s.replace(field,bad) for s in [self.compact,self.full]],self.data)
        with self.assertRaises(ValueError):
            focus87([self.compact,self.full,self.full],self.data)
    def test_wiring(self):
        with patch.object(session,'verify'),patch.object(session.runpy,'run_path') as lookup:
            calls=[]
            lookup.return_value={'run_image':lambda *a,**kw:calls.append((a,kw))}
            session.run(offline=True)
            self.assertEqual(len(calls),1)
            a,kw=calls[0]
            self.assertEqual(a[0],'var53c37z87-auto')
            self.assertIs(kw['verify_only'],True)
            self.assertEqual(a[3],session.INPUTS/'system.apfs')
            self.assertEqual(session.VARIANTS[a[0]]+6,236)
        for file in ['container-run.py','var49t-liveact.py','manet_z20e_compare.py','manet_z80_review.py']:
            source=(session.TOOLS/file).read_text(encoding='utf8')
            compile(source,file,'exec')
            if file=='container-run.py':
                self.assertIn('import manet_z87_session as early24',source)
                self.assertIn("if variant=='var53c37z87-auto':",source)
                self.assertIn('"var53c37z87-auto"',source)
                for line in source.splitlines():
                    if '"var53c37z86"' in line:self.assertIn('"var53c37z87"',line)
            else:
                self.assertIn('z87',source)
                for line in source.splitlines():
                    if 'z86' in line:self.assertIn('z87',line)

if __name__=='__main__':
    main()
