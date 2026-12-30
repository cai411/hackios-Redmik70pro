"""Offline checks for z89 coverage, attribution and isolated startup."""
from unittest import TestCase, main
from unittest.mock import patch
import manet_z89_session as session
from manet_cc_latency import focus89


class PanelTest(TestCase):
    data={'focus87':{'panel':{'scale_skip':6}}}
    def lines(self):
        out=[]
        for p in (4,6,8):
            out.extend([
                f'manet-z89a: p={p} bound=4 plain=2 screen=1 prior=1 prior_gpu=0 avoid=1 priority=1 skip=2',
                f'manet-z89b: p={p} saved=3 probe=4 hit=0 matched=0 cpu=0 gpu=0 sample=0 diff=1 expired=1 busy=0',
                f'manet-z89c: p={p} from=0 to=0 draw=0 consumer=0 sid=0 serial=0 w=0 h=0 pitch=0 x=0 y=0 n=0 age=0 kind=0 same=0'])
        out[-2:]=[
            'manet-z89b: p=8 saved=3 probe=4 hit=2 matched=1 cpu=1 gpu=1 sample=0 diff=1 expired=1 busy=0',
            'manet-z89c: p=8 from=5 to=9 draw=20 consumer=22 sid=44 serial=6 w=828 h=1792 pitch=3328 x=220 y=44 n=208 age=5000 kind=2 same=1']
        return out
    def test_match(self):
        result=focus89(self.lines(),self.data)
        self.assertEqual(result['8']['gpu'],1)
        self.assertEqual(result['4']['hit'],0)
    def test_reject(self):
        for a,b in [('n=208','n=810'),('from=5','from=9'),('age=5000','age=100000'),
                    ('kind=2','kind=3'),('prior=1','prior=3'),('skip=2','skip=1'),
                    ('probe=4','probe=3'),('matched=1','matched=0'),('serial=6','serial=0'),
                    ('pitch=3328','pitch=3280'),('gpu=1','gpu=0'),('consumer=22','consumer=20')]:
            with self.subTest(a=a),self.assertRaises(ValueError):
                focus89([x.replace(a,b) for x in self.lines()],self.data)
        for bad in [self.lines()[:-1],self.lines()*2]:
            with self.assertRaises(ValueError):
                focus89(bad,self.data)
    def test_wiring(self):
        with patch.object(session,'verify'),patch.object(session.runpy,'run_path') as lookup:
            calls=[]
            lookup.return_value={'run_image':lambda *a,**kw:calls.append((a,kw))}
            session.run(offline=True)
            self.assertEqual(len(calls),1)
            a,kw=calls[0]
            self.assertEqual(a[0],'var53c37z89-auto')
            self.assertIs(kw['verify_only'],True)
            self.assertEqual(a[3],session.INPUTS/'system.apfs')
            self.assertEqual(session.VARIANTS[a[0]]+6,236)
        for file in ['container-run.py','var49t-liveact.py','manet_z20e_compare.py','manet_z80_review.py']:
            source=(session.TOOLS/file).read_text(encoding='utf8')
            compile(source,file,'exec')
            if file=='container-run.py':
                self.assertIn('import manet_z89_session as early24',source)
                self.assertIn("if variant=='var53c37z89-auto':",source)
                self.assertIn('"var53c37z89-auto"',source)
                for line in source.splitlines():
                    if '"var53c37z88"' in line:self.assertIn('"var53c37z89"',line)
            else:
                self.assertIn('z89',source)
                for line in source.splitlines():
                    if 'z88' in line:self.assertIn('z89',line)

if __name__=='__main__':
    main()
