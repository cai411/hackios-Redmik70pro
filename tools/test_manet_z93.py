"""Offline checks for z93 coverage, attribution and isolated startup."""
from unittest import TestCase, main
from unittest.mock import patch
import manet_z93_session as session
from manet_cc_latency import focus93


class PanelTest(TestCase):
    def lines(self):
        return [f'manet-z93: p={p} jobs=4 lead=1 span=20 tail=3 tex=4 mask=5 matrix=6 over=5 tc=2 mc=2 xc=3 bc=9' for p in '468']
    def test_match(self):
        self.assertEqual(focus93(self.lines())['8']['mask'],5)
    def test_reject(self):
        for a,b in [('span=20','span=19'),('jobs=4','jobs=0'),('xc=3','xc=0'),('tail=3','tail=-1')]:
            with self.subTest(a=a),self.assertRaises(ValueError):
                focus93([x.replace(a,b) for x in self.lines()])
        for bad in [self.lines()[:-1],self.lines()*2]:
            with self.assertRaises(ValueError):
                focus93(bad)
    def test_wiring(self):
        with patch.object(session,'verify'),patch.object(session.runpy,'run_path') as lookup:
            calls=[]
            lookup.return_value={'run_image':lambda *a,**kw:calls.append((a,kw))}
            session.run(offline=True)
            self.assertEqual(len(calls),1)
            a,kw=calls[0]
            self.assertEqual(a[0],'var53c37z93-auto')
            self.assertIs(kw['verify_only'],True)
            self.assertEqual(a[3],session.INPUTS/'system.apfs')
            self.assertEqual(session.VARIANTS[a[0]]+6,236)
        for file in ['container-run.py','var49t-liveact.py','manet_z20e_compare.py','manet_z80_review.py']:
            source=(session.TOOLS/file).read_text(encoding='utf8')
            compile(source,file,'exec')
            if file=='container-run.py':
                self.assertIn('import manet_z93_session as early24',source)
                self.assertIn("if variant=='var53c37z93-auto':",source)
                self.assertIn('"var53c37z93-auto"',source)
                for line in source.splitlines():
                    if '"var53c37z92"' in line:self.assertIn('"var53c37z93"',line)
            else:
                self.assertIn('z93',source)
                for line in source.splitlines():
                    if 'z92' in line:self.assertIn('z93',line)

if __name__=='__main__':
    main()
