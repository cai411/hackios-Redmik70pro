"""Synthetic coverage for the release analysis, including incomplete inputs."""
import unittest

from manet_z16d_timing import instrument
from manet_z16d_waits import analyze


def sample():
    lines = [
        'manet-c30: ownerT tid=10 end=1 kernel=0 proc=backboardd name=com.apple.coreanimation.display.primary',
        'manet-c30: desk37 p=1 n=1 dt=100000 gap=90000 total=10000 id=1 begin=10000 end=90000 done=100000',
    ]
    for phase in range(2, 10):
        base = (phase - 1) * 100000
        lines.extend((
            f'manet-z16d: hid p={phase} posted={base} read={base+100} start={base+110} end={base+200}',
            f'manet-c30: submitR id={phase} tid=11 same=1 at={base+80000} gap=100000 runnable=500 '
            f'cpu=100 off={base+200} ready={base+79100} run={base+79300} pri=54',
            f'manet-c30: endR id={phase} tid=10 same=1 gap=100000 runnable=11000 cpu=10000 '
            f'usr=9900 core=2 wait=40000 from=44 hint=0 irq=0 result=0 precise=1',
            f'manet-z16: put={phase} f={phase} sid=20 spans=1 cpu=0 first=0 use=1 reuse=1 delta=10 keep=0 clear=46',
            f'manet-c30: showV n={phase} f={phase} sid=20 used={phase} read=16 bad=0 '
            f'take={base+98000} done={base+100000} waitX=1300',
            f'manet-c30: desk37 p={phase} n={phase} dt=100000 gap=90000 total=10000 id={phase} '
            f'begin={base+80000} end={base+90000} done={base+100000}'))
        if phase in (5, 7, 9):
            for i, start in enumerate((base+200, base+22000)):
                lines.append(f'manet-z16d: T {phase} {i} 10 {start} {start+20000} {start+20300} '
                             f'{start+20400} {start+20450} {start+20500}')
            lines.append(f'manet-z16d: timers p={phase} tid=10 kept=2 other=1 lost=0')
    return '\n'.join(lines) + '\n'


class ReleaseTests(unittest.TestCase):
    def test_complete(self):
        r = analyze(sample())
        self.assertTrue(r['verified'], r['errors'])
        self.assertEqual(r['phases']['9']['from_dispatch_end']['to_done'], 99800)
        self.assertEqual(r['phases']['9']['from_post']['to_done'], 100000)
        self.assertEqual(r['phases']['9']['before_50ms_content'], {'changed': 1})
        self.assertEqual(r['phases']['7']['timers']['after_due_us']['p95'], 500)
        self.assertEqual(r['timers']['5'][0]['timer_after_leeway'], 100)
        self.assertEqual(r['timers']['5'][1]['queue'], 50)
        self.assertEqual(r['timers']['5'][1]['callback'], 50)
        row = r['rows'][-1]
        self.assertEqual(row['timer_ids'], [0, 1])
        self.assertEqual(row['end_blocked'], 89000)
        self.assertEqual(row['last_wake_to_begin'], 37500)
        self.assertEqual(row['submit']['dispatch_delay'], 200)
        self.assertFalse(row['submit']['primary'])

    def test_skip_in_flight(self):
        s = sample().replace('end=800200', 'end=880001')
        g = analyze(s)['phases']['9']
        self.assertIsNone(g['from_dispatch_end'])
        self.assertEqual(g['from_post']['to_begin'], 80000)

    def test_idle_fresh_fallback(self):
        for key, new, expected in (('delta=10', 'delta=0', 'idle'),
                                   ('reuse=1', 'reuse=0', 'fresh'),
                                   ('use=1 reuse=', 'use=0 reuse=', 'unknown'),
                                   ('read=16', 'read=0', 'unknown'),
                                   ('sid=20 used=', 'sid=21 used=', 'unknown')):
            with self.subTest(new):
                r = analyze(sample().replace(key, new))
                self.assertIsNone(r['phases']['5']['from_post'])
                self.assertEqual(r['phases']['5']['content'], {expected: 1})
                self.assertEqual(r['content_verified'], expected != 'unknown')

    def test_replay_cannot_fill_missing_observations(self):
        for value in ('manet-z16d: T 5 0', 'manet-z16d: hid p=7',
                      'manet-z16d: timers p=9', 'manet-c30: showV n=8'):
            with self.subTest(value):
                s = sample().replace(value, 'omitted', 1) + '--- kernel message buffer ---\n' + sample()
                self.assertFalse(analyze(s)['verified'])

    def test_trace_conflicts_rejected(self):
        for key, changed in (
                ('kept=2', 'kept=3'), ('lost=0', 'lost=1'),
                ('T 7 1 10', 'T 7 1 11'), ('T 5 1', 'T 5 0'),
                ('420200 420500', '420600 420500'),
                ('posted=800000', 'posted=900000')):
            with self.subTest(changed):
                s = sample().replace(key, changed, 1)
                self.assertNotEqual(s, sample())
                self.assertFalse(analyze(s)['verified'])

    def test_legacy_up_is_explicit(self):
        s = '\n'.join(x for x in sample().splitlines() if 'manet-z16d:' not in x)
        s += '\n--- kernel message buffer ---\n[  0.800001]: manet-c30: auto37 up=3 ms=800 count=26\n'
        r = analyze(s)
        self.assertFalse(r['verified'])
        self.assertFalse(r['hid_verified'])
        self.assertFalse(r['timers_verified'])
        self.assertEqual(r['phases']['9']['from_auto37_log']['to_done'], 99999)
        self.assertNotIn('from_post', r['phases']['9'])
        self.assertIsNone(r['phases']['8']['event'])

    def test_locked_source_anchors(self):
        s = 'static unsigned downE,moveE,upE,failE;\n        if(!ok)failures36++;\n        zb_stop();'
        self.assertIn('manet-z16d: hid p=', instrument(s))
        for bad in (s + s, '', s[:-1]):
            with self.assertRaises(ValueError):
                instrument(bad)


if __name__ == '__main__':
    unittest.main()
