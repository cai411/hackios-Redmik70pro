"""Offline tests for the packed texture queue and the driver timing verdict."""
from unittest import TestCase, main
from manet_z108_audit import audit, receipts


class QueueCounters(TestCase):
    def setUp(self):
        self.lines = [
            'manet-z108: cooldown=1 touch=0 live=3 whole=0 panel=1 other=2 collect=1 closed=0 failed=0 budget=0 phase=0 plan=0 waiting=4 direct=0',
            'manet-z108q: saved=1 drained=1 expired=0 canceled=0 pending=0 retries=5 busy=3 unready=1',
            'manet-z108t: repeat=100 save=120 submit=230 check=300 use=340 delay=110 cost=25',
        ]
        self.prior = dict(admission106=dict(repeated=12, selected=1),
                          bands106=[dict(checked=0, used=0), dict(checked=2, used=5),
                                    dict(checked=1, used=0)])

    def test_drained(self):
        result = audit(self.lines, self.prior)
        self.assertEqual(result['queue108']['drained'], 1)
        self.assertEqual(result['reasons108']['waiting'], 4)
        self.assertEqual(result['times108']['delay'], 110)

    def test_direct(self):
        self.lines[0] = self.lines[0].replace('waiting=4 direct=0', 'waiting=0 direct=1')
        self.lines[1] = 'manet-z108q: saved=0 drained=0 expired=0 canceled=0 pending=0 retries=0 busy=0 unready=0'
        self.lines[2] = self.lines[2].replace('save=120', 'save=0').replace('delay=110 cost=25','delay=0 cost=0')
        self.prior['admission106']['repeated'] = 9
        self.assertEqual(audit(self.lines, self.prior)['reasons108']['direct'], 1)

    def test_direct_after_expiration(self):
        self.lines[0] = self.lines[0].replace('waiting=4 direct=0', 'waiting=3 direct=1')
        self.lines[1] = self.lines[1].replace('drained=1 expired=0', 'drained=0 expired=1')
        self.lines[2] = 'manet-z108t: repeat=100 save=120 submit=45001 check=45002 use=45003 delay=0 cost=25'
        self.assertEqual(audit(self.lines, self.prior)['queue108']['expired'], 1)

    def test_no_submission(self):
        self.prior['admission106']['selected'] = 0
        self.prior['bands106'] = [dict(checked=0, used=0) for _ in range(3)]
        self.lines[2] = 'manet-z108t: repeat=100 save=120 submit=0 check=0 use=0 delay=0 cost=25'
        for key in ('expired', 'canceled', 'pending'):
            lines = self.lines.copy()
            lines[1] = lines[1].replace('drained=1', 'drained=0').replace(key+'=0', key+'=1')
            with self.subTest(outcome=key):
                self.assertEqual(audit(lines, self.prior)['queue108'][key], 1)

    def test_no_candidates(self):
        import re
        lines = [re.sub('=[0-9]+', '=0', s) for s in self.lines]
        prior = dict(admission106=dict(repeated=0, selected=0),
                     bands106=[dict(checked=0, used=0) for _ in range(3)])
        self.assertEqual(audit(lines, prior)['times108']['submit'], 0)

    def test_reject_bad_outcomes(self):
        for i, old, new in (
            (0,'cooldown=1','cooldown=0'), (0,'live=3','live=4294967296'),
            (0,'waiting=4 direct=0','waiting=3 direct=1'),
            (1,'saved=1','saved=0'), (1,'expired=0','expired=1'), (1,'pending=0','pending=1'),
            (1,'drained=1','drained=0'), (1,'busy=3','busy=4'), (1,'unready=1','unready=2'),
            (1,'retries=5','retries=1'), (2,'delay=110','delay=120'), (2,'cost=25','cost=111'),
            (2,'repeat=100','repeat=125'), (2,'check=300','check=0'), (2,'check=300','check=220'),
            (2,'use=340','use=0'), (2,'use=340','use=290'), (2,'save=120','save=0'),
            (2,'submit=230 check=300 use=340 delay=110','submit=33454 check=33454 use=33455 delay=33334')
        ):
            lines = self.lines.copy()
            lines[i] = lines[i].replace(old, new)
            with self.subTest(old=old,new=new), self.assertRaises(ValueError):
                audit(lines, self.prior)

    def test_reject_missing_or_duplicated_counter(self):
        for i in range(3):
            with self.assertRaises(ValueError):
                audit(self.lines[:i]+self.lines[i+1:], self.prior)
            with self.assertRaises(ValueError):
                audit(self.lines+[self.lines[i]], self.prior)

    def test_reject_selection_mismatch(self):
        self.prior['admission106']['selected'] = 0
        with self.assertRaises(ValueError):
            audit(self.lines, self.prior)


class Paths256(TestCase):
    def test_count_only_final_k1_k2_rows(self):
        from manet_z108_report import rows_by_path
        fixture=dict(rows256={'kind1':dict(fast=6,checked=2,fallback=1),
                              'kind2':dict(fast=9,checked=3,fallback=0)},
                     copies106=dict(copy1=3,copy2=8,checks=2),
                     slots=dict(hits=dict(uses0=10,uses1=30),
                                audits=[dict(checked=3,stale=99),dict(checked=45)]))
        for other in (dict(kind=2,n=96),dict(kind=0,n=256)):
            view=dict(focus95=dict(slots=[dict(kind=1,n=256),other]))
            self.assertEqual(rows_by_path(fixture,view),
                             dict(fast=15,original=1,copy=11,check=10,reuse=10,total=47))


class DriverReceipts(TestCase):
    def setUp(self):
        self.rows = [dict(frame=10+i, phase=2, end=100*i, fence=f, pixels=256 if f else 0)
                     for i,f in enumerate((0x3802, 0, 0x3803))]
        self.data = dict(errors=[], touch=dict(timing_verified=True),
                         target_accounting=dict(verified=True), timing=dict(rows=self.rows),
                         retained=dict(samples=3, unconfirmed=0))

    def test_unchanged_swap_has_no_fence(self):
        self.assertEqual(receipts(self.data, self.data['timing'], True), 2)

    def test_reject_missing_or_misordered_receipts(self):
        for i, key, value in ((0,'fence',0), (1,'pixels',1), (2,'fence',0x3804),
                              (2,'fence',0x3802), (2,'frame',13), (2,'end',90)):
            rows = self.rows.copy()
            rows[i] = dict(rows[i], **{key:value})
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                receipts(self.data, dict(rows=rows), True)
        with self.assertRaises(ValueError):
            receipts(self.data, dict(rows=self.rows[:-1]), True)

    def test_unchecked_can_never_be_verified(self):
        self.rows.insert(0, dict(frame=9, phase=2, end=0, fence=0, pixels=168))
        diag = dict(rows=self.rows, unchecked=9, verified=False, writes=2)
        self.data.update(confirmed_only=diag, errors=['missing verified gesture timing'],
                         touch=dict(timing_verified=False), timing=dict(reason='unchecked swaps'),
                         retained=dict(samples=4, unconfirmed=1))
        self.assertEqual(receipts(self.data, diag, False), 2)
        with self.assertRaises(ValueError):
            receipts(self.data, diag, True)
        self.rows[2]['pixels'] = 16
        with self.assertRaises(ValueError):
            receipts(self.data, diag, False)


if __name__ == '__main__':
    main()
