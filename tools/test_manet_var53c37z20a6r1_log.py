import runpy
import unittest
import manet_z20a6r1_session as session
from manet_var53c37z20a6r1_log import counters


class SubmissionEvidence(unittest.TestCase):
    line=('manet-z26: hook=1 submits=1 ib=3 accesses=2 manifest=1 complete=1 '
          'reasons=0 flags=49 waits=0 signals=1')

    def test_profile(self):
        runner=runpy.run_path(str(session.TOOLS/'container-run.py'))
        self.assertEqual(runner['input_version'](session.VARIANT,startup='fv896'),session.VERSION)
        self.assertEqual(runner['PROFILES'][session.VARIANT],runner['PROFILES']['var53c37z20a5-auto'])

    def test_no_false_success(self):
        self.assertIn('candidate only',counters(self.line)['stage'])
        for line in ('',self.line+'\n'+self.line,self.line.replace('hook=1','hook=0')):
            self.assertNotIn('hook',counters(line))

    def test_rejection_reasons(self):
        for old,new,why in [
                ('ib=3','ib=0','no draw'),
                ('flags=49','flags=1','unsupported kernel'),
                ('waits=0','waits=1','input sync'),
                ('manifest=1','manifest=0','incomplete'),
                ('complete=1','complete=0','incomplete'),
                ('reasons=0','reasons=ff','incomplete'),
                ('ib=3','ib=33','exceeds'),
                ('ib=3 accesses=2','ib=9 accesses=160','exceeds')]:
            with self.subTest(change=new):
                self.assertIn(why,counters(self.line.replace(old,new))['stage'])
