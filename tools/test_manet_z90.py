"""Offline checks for z90 coverage, attribution and isolated startup."""
from unittest import TestCase, main
from unittest.mock import patch
import manet_z90_session as session
from manet_cc_latency import focus90


class PanelTest(TestCase):
    def lines(self):
        out=[]
        for p in (4,6,8):
            out.extend([
                f'manet-z90a: p={p} targets=5 armed=5 pairs=2 jobs=4 ok=4 applied=331200 mixed=331200 follow=2 linked=82593 chain=1 peak=2',
                f'manet-z90b: p={p} staged=331296 front=165600 back=248289 full=2 checked=189312 area=332928 tail=1728',
                f'manet-z76g: p={p} jobs=4 ok=4 area=332928 used=331200 mixed=331200 zoom=0 intermediate=331200 cpu=0 stale=0 us=8 peak=2'])
        return out
    def test_match(self):
        result=focus90(self.lines(),{})
        self.assertEqual(result['8']['skipped_stage_bytes'],1655556)
        self.assertEqual(result['4']['skipped_reference_pixels'],143616)
    def test_reject(self):
        for a,b in [('follow=2','follow=0'),('chain=1','chain=0'),('peak=2','peak=4'),
                    ('targets=5','targets=3'),('back=248289','back=1'),('full=2','full=4'),
                    ('staged=331296','staged=1'),('checked=189312','checked=0'),
                    ('intermediate=331200','intermediate=320000'),('tail=1728','tail=2000'),
                    ('applied=331200','applied=350000'),('linked=82593','linked=0')]:
            with self.subTest(a=a),self.assertRaises(ValueError):
                focus90([x.replace(a,b) for x in self.lines()],{})
        for bad in [self.lines()[:-1],self.lines()*2]:
            with self.assertRaises(ValueError):
                focus90(bad,{})
    def test_wiring(self):
        with patch.object(session,'verify'),patch.object(session.runpy,'run_path') as lookup:
            calls=[]
            lookup.return_value={'run_image':lambda *a,**kw:calls.append((a,kw))}
            session.run(offline=True)
            self.assertEqual(len(calls),1)
            a,kw=calls[0]
            self.assertEqual(a[0],'var53c37z90-auto')
            self.assertIs(kw['verify_only'],True)
            self.assertEqual(a[3],session.INPUTS/'system.apfs')
            self.assertEqual(session.VARIANTS[a[0]]+6,236)
        for file in ['container-run.py','var49t-liveact.py','manet_z20e_compare.py','manet_z80_review.py']:
            source=(session.TOOLS/file).read_text(encoding='utf8')
            compile(source,file,'exec')
            if file=='container-run.py':
                self.assertIn('import manet_z90_session as early24',source)
                self.assertIn("if variant=='var53c37z90-auto':",source)
                self.assertIn('"var53c37z90-auto"',source)
                for line in source.splitlines():
                    if '"var53c37z89"' in line:self.assertIn('"var53c37z90"',line)
            else:
                self.assertIn('z90',source)
                for line in source.splitlines():
                    if 'z89' in line:self.assertIn('z90',line)

if __name__=='__main__':
    main()
