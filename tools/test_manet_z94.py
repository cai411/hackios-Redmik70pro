"""Offline checks for z94 coverage, attribution and isolated startup."""
from unittest import TestCase, main
from unittest.mock import patch
import manet_z94_session as session
from manet_cc_latency import focus94


class PanelTest(TestCase):
    def lines(self):
        return ['manet-z94: early=3 clipped=1 left=0 right=2 down=1',
                'manet-z94m: trials=60 hits=12 pixels=1800 busy=3 stop=0 audits=16 bad=0']+[
                f'manet-z91: p={p} skip=1 accepted=2 overlap=85 changed=0 exact=85 remap=56' for p in '468']
    def test_match(self):
        self.assertEqual(focus94(self.lines())['packet']['clipped'],1)
    def test_reject(self):
        for a,b in [('clipped=1','clipped=4'),('early=3','early=17'),('bad=0','bad=1'),('right=2','right=3'),('hits=12','hits=1')]:
            with self.subTest(a=a),self.assertRaises(ValueError):
                focus94([x.replace(a,b) for x in self.lines()])
        for bad in [self.lines()[:-1],self.lines()*2]:
            with self.assertRaises(ValueError):
                focus94(bad)
    def test_wiring(self):
        with patch.object(session,'verify'),patch.object(session.runpy,'run_path') as lookup:
            calls=[]
            lookup.return_value={'run_image':lambda *a,**kw:calls.append((a,kw))}
            session.run(offline=True)
            self.assertEqual(len(calls),1)
            a,kw=calls[0]
            self.assertEqual(a[0],'var53c37z94-auto')
            self.assertIs(kw['verify_only'],True)
            self.assertEqual(a[3],session.INPUTS/'system.apfs')
            self.assertEqual(session.VARIANTS[a[0]]+6,236)
        for file in ['container-run.py','var49t-liveact.py','manet_z20e_compare.py','manet_z80_review.py']:
            source=(session.TOOLS/file).read_text(encoding='utf8')
            compile(source,file,'exec')
            if file=='container-run.py':
                self.assertIn('import manet_z94_session as early24',source)
                self.assertIn("if variant=='var53c37z94-auto':",source)
                self.assertIn('"var53c37z94-auto"',source)
                for line in source.splitlines():
                    if '"var53c37z93"' in line:self.assertIn('"var53c37z94"',line)
            else:
                self.assertIn('z94',source)
                for line in source.splitlines():
                    if 'z93' in line:self.assertIn('z94',line)

if __name__=='__main__':
    main()
