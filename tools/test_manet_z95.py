"""Offline checks for z95 coverage, attribution and isolated startup."""
from unittest import TestCase, main
from unittest.mock import patch
import manet_z95_session as session
from manet_cc_latency import focus95


class PanelTest(TestCase):
    def lines(self):
        return ['manet-z95: observed=40 repeat=10 cross=4 same=2 collision=3 selected=1 kind=2 width=3 shape=4 axis=1 grid=2 covered=0 canonical=1',
                'manet-z95m: trials=60 hits=12 pixels=1800 busy=3 stop=0 audits=16 bad=0',
                'manet-z95t: slot=0 kind=1 n=256 w=288 h=80 x=65536 dx=65536 rows=80',
                'manet-z78: p=8 mask=0 seen=85 eligible=75 locked=10 plan=0 submitted=1 done=1 area=66240 failed=0 peak=1500 checked=5 diff=0 stale=0 uses=12 px=3072 filtered=3072 partial=0 geometry=17 rows=80']
    def test_match(self):
        self.assertEqual(focus95(self.lines())['slots'][0]['n'],256)
    def test_reject(self):
        for a,b in [('rows=80','rows=0'),('repeat=10','repeat=5'),('selected=1','selected=0'),('bad=0','bad=1'),('hits=12','hits=1')]:
            with self.subTest(a=a),self.assertRaises(ValueError):
                focus95([x.replace(a,b) for x in self.lines()])
        for bad in [self.lines()[:-1],self.lines()*2]:
            with self.assertRaises(ValueError):
                focus95(bad)
    def test_wiring(self):
        with patch.object(session,'verify'),patch.object(session.runpy,'run_path') as lookup:
            calls=[]
            lookup.return_value={'run_image':lambda *a,**kw:calls.append((a,kw))}
            session.run(offline=True)
            self.assertEqual(len(calls),1)
            a,kw=calls[0]
            self.assertEqual(a[0],'var53c37z95-auto')
            self.assertIs(kw['verify_only'],True)
            self.assertEqual(a[3],session.INPUTS/'system.apfs')
            self.assertEqual(session.VARIANTS[a[0]]+6,236)
        for file in ['container-run.py','var49t-liveact.py','manet_z20e_compare.py','manet_z80_review.py']:
            source=(session.TOOLS/file).read_text(encoding='utf8')
            compile(source,file,'exec')
            if file=='container-run.py':
                self.assertIn('import manet_z95_session as early24',source)
                self.assertIn("if variant=='var53c37z95-auto':",source)
                self.assertIn('"var53c37z95-auto"',source)
                for line in source.splitlines():
                    if '"var53c37z94"' in line:self.assertIn('"var53c37z95"',line)
            else:
                self.assertIn('z95',source)
                for line in source.splitlines():
                    if 'z94' in line:self.assertIn('z95',line)

if __name__=='__main__':
    main()
