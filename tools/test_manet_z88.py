"""Offline checks for z88 coverage, attribution and isolated startup."""
from unittest import TestCase, main
from unittest.mock import patch
import manet_z88_session as session
from manet_cc_latency import focus88


class PanelTest(TestCase):
    data={'focus87':{'panel':{'armed':4,'whole':1}}}
    def lines(self):
        out=[]
        for p in (4,6,8):
            out.extend([
                f'manet-z88a: p={p} armed=1 nearest=0 sampled=0 in=0 out=0 other=0 alias=0 limit=0',
                f'manet-z88b: p={p} copy=0 full=0 held=0 external=0 blended=0 forwarded=0',
                f'manet-z88c: p={p} empty=1 changed=2'])
        out[-3:]=[
            'manet-z88a: p=8 armed=2 nearest=1483776 sampled=370944 in=0 out=1112832 other=0 alias=0 limit=0',
            'manet-z88b: p=8 copy=1854720 full=1 held=1112832 external=1112832 blended=1112832 forwarded=370944',
            'manet-z88c: p=8 empty=0 changed=0']
        return out
    def test_disjoint(self):
        result=focus88(self.lines(),self.data)
        self.assertEqual(result['8']['whole'],1)
        self.assertEqual(result['4']['whole'],0)
    def test_refusals(self):
        for a,b in [('forwarded=370944','forwarded=370943'),('full=1','full=2'),
                    ('changed=2','changed=897'),('out=1112832','out=0'),('empty=1','empty=0'),
                    ('armed=2','armed=3'),('nearest=1483776','nearest=0')]:
            with self.subTest(a=a),self.assertRaises(ValueError):
                focus88([x.replace(a,b) for x in self.lines()],self.data)
        for bad in [self.lines()[:-1],self.lines()*2]:
            with self.assertRaises(ValueError):
                focus88(bad,self.data)
    def test_wiring(self):
        with patch.object(session,'verify'),patch.object(session.runpy,'run_path') as lookup:
            calls=[]
            lookup.return_value={'run_image':lambda *a,**kw:calls.append((a,kw))}
            session.run(offline=True)
            self.assertEqual(len(calls),1)
            a,kw=calls[0]
            self.assertEqual(a[0],'var53c37z88-auto')
            self.assertIs(kw['verify_only'],True)
            self.assertEqual(a[3],session.INPUTS/'system.apfs')
            self.assertEqual(session.VARIANTS[a[0]]+6,236)
        for file in ['container-run.py','var49t-liveact.py','manet_z20e_compare.py','manet_z80_review.py']:
            source=(session.TOOLS/file).read_text(encoding='utf8')
            compile(source,file,'exec')
            if file=='container-run.py':
                self.assertIn('import manet_z88_session as early24',source)
                self.assertIn("if variant=='var53c37z88-auto':",source)
                self.assertIn('"var53c37z88-auto"',source)
                for line in source.splitlines():
                    if '"var53c37z87"' in line:self.assertIn('"var53c37z88"',line)
            else:
                self.assertIn('z88',source)
                for line in source.splitlines():
                    if 'z87' in line:self.assertIn('z88',line)

if __name__=='__main__':
    main()
