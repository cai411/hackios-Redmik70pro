"""Offline tests for the z107 row accounting interface."""
from unittest import TestCase, main
from manet_z107_audit import audit


class RowCounters(TestCase):
    def setUp(self):
        self.lines = [
            'manet-z107: total=30 flagged=24 step=6 x=8 y=10 center=6 view=1 bounds=2 accepted=1',
            'manet-z107p: tested=200 flagged=151 step=55 x=61 small=32 phase=24 bounds=21 eligible=7 selected_flag=1 project=353',
            'manet-z107c: flagged=240 checks=60 copied=180',
        ]
        self.prior = dict(admission106=dict(eligible=7,selected=1),
                          copies106=dict(checks=70,copy1=120,copy2=100))

    def test_distinct_populations(self):
        x = audit(self.lines, self.prior)
        self.assertEqual(x['sample107']['accepted'],1)
        self.assertEqual(x['packed107']['project'],353)
        self.assertEqual(x['copy107']['copied'],180)
        # A valid selected row may have a zero fourth parameter.
        self.lines[1] = self.lines[1].replace('selected_flag=1','selected_flag=0')
        self.assertEqual(audit(self.lines,self.prior)['packed107']['selected_flag'],0)

    def test_no_hits(self):
        import re
        markers = [re.sub('=[0-9]+','=0',m) for m in self.lines]
        prior = dict(admission106=dict(eligible=0,selected=0), copies106=dict(checks=0,copy1=0,copy2=0))
        self.assertEqual(audit(markers,prior)['copy107']['copied'],0)

    def test_reject_invalid_counts(self):
        for i,old,new in [
                (0,'total=30','total=31'), (0,'flagged=24','flagged=31'),
                (0,'accepted=1','accepted=4'), (0,'bounds=2','bounds=5'),
                (1,'tested=200','tested=199'), (1,'flagged=151','flagged=201'),
                (1,'flagged=151','flagged=0'), (1,'selected_flag=1','selected_flag=2'),
                (1,'project=353','project=4294967296'), (2,'checks=60','checks=59'),
                (2,'checks=60 copied=180','checks=71 copied=169'),
                (2,'checks=60 copied=180','checks=19 copied=221')]:
            lines = self.lines.copy()
            lines[i] = lines[i].replace(old,new)
            with self.subTest(old=old,new=new), self.assertRaises(ValueError):
                audit(lines,self.prior)

    def test_cross_check_previous_counters(self):
        for change in (dict(eligible=6),dict(selected=0)):
            prior = dict(self.prior,admission106=dict(self.prior['admission106'],**change))
            with self.subTest(change=change), self.assertRaises(ValueError):
                audit(self.lines,prior)
        self.lines[1] = self.lines[1].replace('flagged=151','flagged=200').replace('selected_flag=1','selected_flag=0')
        with self.assertRaises(ValueError):audit(self.lines,self.prior)

    def test_reject_duplicate_or_missing(self):
        for i in range(3):
            with self.assertRaises(ValueError):audit(self.lines+[self.lines[i]],self.prior)
            with self.assertRaises(ValueError):audit(self.lines[:i]+self.lines[i+1:],self.prior)


if __name__=='__main__':
    main()
