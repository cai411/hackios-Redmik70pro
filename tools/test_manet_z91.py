"""Offline checks for z91 coverage, attribution and isolated startup."""
from unittest import TestCase, main
from unittest.mock import patch
import manet_z91_session as session
from manet_cc_latency import focus91


class PanelTest(TestCase):
    data={'focus90':{p:dict(targets=6,pairs=2,linked=165393,staged=331296) for p in '468'}}
    def lines(self):
        return [f'manet-z91: p={p} skip=1 accepted=2 overlap=165600 changed=207 exact=165393 remap=82800' for p in '468']
    def test_match(self):
        results=focus91(self.lines(),self.data)
        self.assertEqual(results['8']['remap'],82800)
    def test_reject(self):
        for a,b in [('remap=82800','remap=165394'),('exact=165393','exact=165392'),
                    ('skip=1','skip=5'),('accepted=2','accepted=1'),('changed=207','changed=0')]:
            with self.subTest(a=a),self.assertRaises(ValueError):
                focus91([x.replace(a,b) for x in self.lines()],self.data)
        for bad in [self.lines()[:-1],self.lines()*2]:
            with self.assertRaises(ValueError):
                focus91(bad,self.data)
    def test_wiring(self):
        with patch.object(session,'verify'),patch.object(session.runpy,'run_path') as lookup:
            calls=[]
            lookup.return_value={'run_image':lambda *a,**kw:calls.append((a,kw))}
            session.run(offline=True)
            self.assertEqual(len(calls),1)
            a,kw=calls[0]
            self.assertEqual(a[0],'var53c37z91-auto')
            self.assertIs(kw['verify_only'],True)
            self.assertEqual(a[3],session.INPUTS/'system.apfs')
            self.assertEqual(session.VARIANTS[a[0]]+6,236)
        for file in ['container-run.py','var49t-liveact.py','manet_z20e_compare.py','manet_z80_review.py']:
            source=(session.TOOLS/file).read_text(encoding='utf8')
            compile(source,file,'exec')
            if file=='container-run.py':
                self.assertIn('import manet_z91_session as early24',source)
                self.assertIn("if variant=='var53c37z91-auto':",source)
                self.assertIn('"var53c37z91-auto"',source)
                for line in source.splitlines():
                    if '"var53c37z90"' in line:self.assertIn('"var53c37z91"',line)
            else:
                self.assertIn('z91',source)
                for line in source.splitlines():
                    if 'z90' in line:self.assertIn('z91',line)

if __name__=='__main__':
    main()
