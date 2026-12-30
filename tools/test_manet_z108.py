"""Offline checks for z108 coverage, attribution and isolated startup."""
from unittest import TestCase, main
from unittest.mock import patch
import manet_z108_session as session
from manet_z96_pacing import gaps,bands
from manet_z97_pacing import regions


class PanelTest(TestCase):
    def test_wiring(self):
        with patch.object(session,'verify'),patch.object(session.runpy,'run_path') as lookup:
            calls=[]
            lookup.return_value={'run_image':lambda *a,**kw:calls.append((a,kw))}
            session.run(offline=True)
            self.assertEqual(len(calls),1)
            a,kw=calls[0]
            self.assertEqual(a[0],'var53c37z108-auto')
            self.assertIs(kw['verify_only'],True)
            self.assertEqual(a[3],session.INPUTS/'system.apfs')
            self.assertEqual(session.VARIANTS[a[0]]+6,236)
        for file in ['container-run.py','var49t-liveact.py','manet_z20e_compare.py','manet_z80_review.py']:
            source=(session.TOOLS/file).read_text(encoding='utf8')
            compile(source,file,'exec')
            if file=='container-run.py':
                self.assertIn('import manet_z108_session as early24',source)
                self.assertIn("if variant=='var53c37z108-auto':",source)
                self.assertIn('"var53c37z108-auto"',source)
                for line in source.splitlines():
                    if '"var53c37z107"' in line:self.assertIn('"var53c37z108"',line)
            else:
                self.assertIn('z108',source)
                for line in source.splitlines():
                    if "'z107'" in line or 'var53c37z107' in line or 'z106|z107' in line:
                        self.assertIn('z108',line)
                if file=='manet_z80_review.py':
                    self.assertIn("data['projection103']=projection103(lines,data['coverage102'])",source)

if __name__=='__main__':
    main()
