"""Check the z109 audit on staged graphics data and reject impossible spans."""
from unittest import TestCase,main
from manet_z109_review import ROOT,counters


class Test109(TestCase):
    def setUp(self):
        self.lines=[s for s in (ROOT/'z109-graphics.log').read_text(encoding='utf8',errors='replace').splitlines()
                    if s.startswith('manet-z109')][:5]

    def test_integrated_sampler(self):
        c=counters(self.lines)
        self.assertGreater(c['history109']['later'],0)
        self.assertGreater(c['history109']['blocked'],0)
        self.assertGreater(c['geometry109']['adapt'],0)

    def test_exclusive_and_parallel(self):
        self.lines[-1]='manet-z109w: bin=2 jobs=1 empty=0 overflow=0 invalid=0 calls=3 one=0 overlap=1 peak=2 parts=3 pixels=1483776 total=80 active=60 multi=20'
        self.assertEqual(counters(self.lines)['groups109'][2]['multi'],20)
        for i,old,new in [(4,'peak=2','peak=1'),(4,'active=60','active=19'),
                          (4,'total=80','total=73'),(4,'calls=3','calls=1'),
                          (0,'changed=0','changed=1'),(1,'step=0','step=1')]:
            lines=self.lines.copy()
            self.assertIn(old,lines[i])
            lines[i]=lines[i].replace(old,new)
            with self.assertRaises(ValueError):
                counters(lines)

    def test_missing_or_duplicate(self):
        for rows in [self.lines[1:],self.lines+self.lines[:1]]:
            with self.assertRaises(ValueError):counters(rows)


if __name__=='__main__':main()
