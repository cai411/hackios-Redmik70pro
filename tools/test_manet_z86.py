"""Offline z86 checks. No session is claimed and no USB command is allowed."""
import unittest
from unittest.mock import patch
import manet_z86_session as session
from manet_cc_latency import focus86

class TestFocus(unittest.TestCase):
    conn='manet-z86: hook=3 found=1 buttons=7 ready=1 loaded=6 skip=0 stop=0 prep=16500 init=1 elapsed=12000'
    glass='manet-z86g: tx=1 calls=12 changed=10 already=2 restored=10 depth=0 elapsed=12000 after=8 later=23000'
    def parse(self,a,b):
        return focus86([a,b],{'first81':{'duration':20000}})
    def test_accounting(self):
        d=self.parse(self.conn,self.glass)
        self.assertEqual(d['connection']['loaded'],6)
        self.assertEqual(d['glass']['after'],8)
        # Budget exhaustion is not a successful warmup for the remaining items.
        partial=self.conn.replace('loaded=6','loaded=2').replace('stop=0','stop=1')
        self.assertTrue(self.parse(partial,self.glass)['connection']['stop'])
        empty='manet-z86: hook=2 found=0 buttons=0 ready=0 loaded=0 skip=0 stop=0 prep=0 init=0 elapsed=0'
        self.assertFalse(self.parse(empty,self.glass)['connection']['found'])
    def test_invalid(self):
        for a,b in [('loaded=6','loaded=5'),('loaded=6','loaded=7'),('found=1','found=0'),
                    ('stop=0','stop=1'),('elapsed=12000','elapsed=20001'),('hook=3','hook=2')]:
            with self.assertRaises(ValueError):self.parse(self.conn.replace(a,b),self.glass)
        for a,b in [('restored=10','restored=9'),('depth=0','depth=1'),('calls=12','calls=11'),
                    ('tx=1','tx=0'),('elapsed=12000','elapsed=20001')]:
            with self.assertRaises(ValueError):self.parse(self.conn,self.glass.replace(a,b))
        for lines in ([self.conn],[self.glass],[self.conn,self.glass,self.glass]):
            with self.assertRaises(ValueError):focus86(lines,{'first81':{'duration':20000}})
    def test_verify_only(self):
        with patch.object(session,'verify') as verify,patch.object(session.runpy,'run_path') as load:
            calls=[]
            load.return_value={'run_image':lambda *a,**k:calls.append((a,k))}
            session.run(offline=True)
            verify.assert_called_once_with(session.VARIANT,session.PAYLOAD)
            self.assertEqual(len(calls),1)
            args,kw=calls[0]
            self.assertIs(kw['verify_only'],True)
            self.assertEqual(args[0],'var53c37z86-auto')
            self.assertEqual(args[3],session.INPUTS/'system.apfs')
    def test_registration(self):
        for file in ['container-run.py','var49t-liveact.py','manet_z20e_compare.py','manet_z80_review.py']:
            source=(session.TOOLS/file).read_text(encoding='utf8')
            compile(source,file,'exec')
            if file=='container-run.py':
                self.assertIn('import manet_z86_session as early24',source)
                self.assertIn('if variant==\'var53c37z86-auto\':',source)
                self.assertIn('"var53c37z86-auto"',source)
                for line in source.splitlines():
                    if '"var53c37z85"' in line:self.assertIn('"var53c37z86"',line)
            else:
                self.assertIn('z86',source)
                for line in source.splitlines():
                    if 'z85b' in line:self.assertIn('z86',line)
if __name__=='__main__':
    unittest.main()
