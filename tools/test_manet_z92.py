"""Offline checks for z92 coverage, attribution and isolated startup."""
from unittest import TestCase, main
from unittest.mock import patch
import manet_z92_session as session
from manet_cc_latency import focus92


class PanelTest(TestCase):
    data={'focus90':{p:dict(targets=6,armed=4,pairs=2,jobs=3) for p in '468'}}
    def lines(self):
        return [f'manet-z92: p={p} defer=2 even=2 partial=4 compact=3' for p in '468']
    def test_match(self):
        self.assertEqual(focus92(self.lines(),self.data)['8']['compact'],3)
    def test_reject(self):
        for a in ('defer=2','even=2','partial=4','compact=3'):
            with self.subTest(a=a),self.assertRaises(ValueError):
                focus92([x.replace(a,a[:-1]+'5') for x in self.lines()],self.data)
        for bad in [self.lines()[:-1],self.lines()*2]:
            with self.assertRaises(ValueError):
                focus92(bad,self.data)
    def test_wiring(self):
        with patch.object(session,'verify'),patch.object(session.runpy,'run_path') as lookup:
            calls=[]
            lookup.return_value={'run_image':lambda *a,**kw:calls.append((a,kw))}
            session.run(offline=True)
            self.assertEqual(len(calls),1)
            a,kw=calls[0]
            self.assertEqual(a[0],'var53c37z92-auto')
            self.assertIs(kw['verify_only'],True)
            self.assertEqual(a[3],session.INPUTS/'system.apfs')
            self.assertEqual(session.VARIANTS[a[0]]+6,236)
        for file in ['container-run.py','var49t-liveact.py','manet_z20e_compare.py','manet_z80_review.py']:
            source=(session.TOOLS/file).read_text(encoding='utf8')
            compile(source,file,'exec')
            if file=='container-run.py':
                self.assertIn('import manet_z92_session as early24',source)
                self.assertIn("if variant=='var53c37z92-auto':",source)
                self.assertIn('"var53c37z92-auto"',source)
                for line in source.splitlines():
                    if '"var53c37z91"' in line:self.assertIn('"var53c37z92"',line)
            else:
                self.assertIn('z92',source)
                for line in source.splitlines():
                    if 'z91' in line:self.assertIn('z92',line)

if __name__=='__main__':
    main()
