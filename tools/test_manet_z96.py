"""Offline checks for z96 coverage, attribution and isolated startup."""
from unittest import TestCase, main
from unittest.mock import patch
import manet_z96_session as session
from manet_z96_pacing import gaps,bands


class PanelTest(TestCase):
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
            self.assertEqual(a[0],'var53c37z96-auto')
            self.assertIs(kw['verify_only'],True)
            self.assertEqual(a[3],session.INPUTS/'system.apfs')
            self.assertEqual(session.VARIANTS[a[0]]+6,236)
        for file in ['container-run.py','var49t-liveact.py','manet_z20e_compare.py','manet_z80_review.py']:
            source=(session.TOOLS/file).read_text(encoding='utf8')
            compile(source,file,'exec')
            if file=='container-run.py':
                self.assertIn('import manet_z96_session as early24',source)
                self.assertIn("if variant=='var53c37z96-auto':",source)
                self.assertIn('"var53c37z96-auto"',source)
                for line in source.splitlines():
                    if '"var53c37z95"' in line:self.assertIn('"var53c37z96"',line)
            else:
                self.assertIn('z96',source)
                for line in source.splitlines():
                    if 'z95' in line:self.assertIn('z96',line)

if __name__=='__main__':
    main()
