import unittest
from manet_var53c37z15b_log import timing, MSG


TRACE = """manet-c30: auto37 armed=241005 reader=1
manet-gpu: c27 trigger=1 first=0
manet-gpu: c19 submit=4 bg=0xff2655b0 previous=3
manet-z15b: window ticket=4 start=100000 open=115000
manet-gpu: c26 cold capture=125000/133000 start=100000 ready=145000 kick=149000 retired=154000 checked=157000
manet-z4: ready at=1000
manet-z4a: prime ms=243905 due=244000 at=2000
manet-c30: showV n=1 f=56 sid=4 used=1 read=16 bad=0 take=3000 done=4000 waitX=900
manet-z15b: gate plan=244000 due=244000 ms=244006 shown=56
manet-z4: down ms=244006 due=244000 at=97000
"""


class Timing(unittest.TestCase):
    def test_normal_delayed_and_late_ready(self):
        self.assertTrue(timing(TRACE)['verified'])
        stalled = TRACE.replace('ms=244006', 'ms=244145').replace('at=97000', 'at=242000')
        self.assertTrue(timing(stalled)['verified'])
        late = stalled.replace('ms=243905', 'ms=244020').replace('due=244000', 'due=244120')
        self.assertTrue(timing(late)['verified'])
        self.assertEqual(timing(late)['delay_ms'], 145)

    def test_capture_race_and_false_receipts(self):
        for field, bad in [('open=115000', 'open=125001'), ('capture=125000', 'capture=99999'),
                           ('ticket=4', 'ticket=3'), ('start=100000 open', 'start=100001 open'),
                           ('read=16', 'read=15'), ('used=1', 'used=0'), ('bad=0', 'bad=1'),
                           ('shown=56', 'shown=55'), ('done=4000', 'done=97000'),
                           ('ms=244006', 'ms=245500'), ('plan=244000', 'plan=244001')]:
            self.assertFalse(timing(TRACE.replace(field, bad))['verified'], field)
        self.assertFalse(timing(TRACE + 'manet-z15b: timeout plan=244000\n')['verified'])

    def test_order_and_missing_rows(self):
        rows = TRACE.splitlines(keepends=True)
        for i, row in enumerate(rows):
            self.assertFalse(timing(TRACE + row)['verified'])
            self.assertFalse(timing(TRACE.replace(row, '') + MSG + '\n' + row)['verified'])
        rows[-2], rows[-3] = rows[-3], rows[-2]
        self.assertFalse(timing(''.join(rows))['verified'])
