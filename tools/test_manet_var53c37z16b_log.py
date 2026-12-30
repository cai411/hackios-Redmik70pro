"""Isolated tests for timing joins, symbol evidence and inherited z16 gates."""
from contextlib import nullcontext
import unittest
from unittest.mock import patch

import manet_var53c37z16b_log as log


SWAPS = """manet-c30: desk37 p=7 n=100 total=1000 dt=16000 gap=15000 id=10 begin=10000 end=20000 done=21000
manet-c30: desk37 p=8 n=101 total=1000 dt=60000 gap=59000 id=11 begin=32000 end=80000 done=81000
manet-c30: desk37 p=9 n=102 total=1000 dt=50000 gap=49000 id=12 begin=85000 end=130000 done=131000
"""
END = ('manet-c30: endR id=11 tid=52 same=1 gap=60000 runnable=54000 cpu=53000 '
       'usr=50000 core=2 wait=4000 from=123 hint=0 irq=0 result=0 precise=1\n')
IDENTITY = ('manet-c30: ownerT tid=52 end=1 kernel=0 proc=backboardd '
            'name=com.apple.coreanimation.display.primary\n'
            'manet-c30: cacheT base=180010000 slide=10000\n')
MARK = '--- kernel message buffer ---\n'
DRAG = 'manet-c30: pcT 8 52 31000 180011000 180012004\n'
RELEASE = 'manet-c30: pcT 9 52 95000 180012000 180011004\n'
BLEND = ('manet-z16b: compare=0 lib=200 vec=120 enabled=1\n'
         'manet-z16b: rows=8 exact=8 diff=0 max=0 mixed=128\n'
         'manet-z16b: eligible=2500 neon=500 bad=0 sent=8 recv=8 exact=8 reject=0 hits=2\n')
TRACE = BLEND + SWAPS + END + MARK + IDENTITY + DRAG + RELEASE


class LocalCache:
    starts = [0x180000000]
    symbol_uuid = b'\x01' * 16

    @staticmethod
    def resolve(addr):
        return 'main', hex(addr), 'QuartzCore+0x4' if addr >= 0x180000000 else ''

    @staticmethod
    def describe(addr):
        return {0x180001000: 'QuartzCore+0x1000 sample_texture+0x4',
                0x180002000: 'QuartzCore+0x2000 blend+0x0'}.get(addr, 'QuartzCore+0x8')


class Profile(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(log, 'Cache', return_value=LocalCache()))
        self.enterContext(patch.object(log, 'cache_symbols',
                                       side_effect=lambda c: nullcontext(c.describe)))

    def analyze(self, text):
        return log.profile(text, log.frames(text))

    def test_join_replay_and_symbol_addresses(self):
        p = self.analyze(TRACE + IDENTITY + '[ 1.234]: ' + DRAG + RELEASE)
        self.assertTrue(p['verified'], p)
        self.assertEqual((p['raw'], p['unique'], p['duplicates']), (4, 2, 2))
        self.assertEqual(p['groups']['down']['all']['resolved'], 2)
        self.assertEqual(p['groups']['down_drag']['before_begin']['functions'],
                         [('sample_texture', 1)])
        self.assertEqual(p['groups']['down_release']['begin_to_end']['callers'],
                         [('sample_texture', 1)])
        self.assertEqual(p['groups']['down_release']['begin_to_end']['functions'],
                         [('blend', 1)])
        self.assertEqual(p['samples'][0]['frame'], 101)

    def test_reject_wrong_or_missing_evidence(self):
        for before, after in (
            ('proc=backboardd', 'proc=other'), ('display.primary', 'display.secondary'),
            ('kernel=0', 'kernel=1'), ('base=180010000', 'base=180020000'),
            ('slide=10000', 'slide=20000'), ('pcT 9 52', 'pcT 9 53'),
            ('pcT 8', 'pcT 3'), ('95000', '79000'), ('95000', '130001'),
            ('31000', '20000'), ('n=100', 'n=99'), (RELEASE, ''), (DRAG, ''),
            ('95000 180012000', '95000 180013000'), ('31000 180011000', '31000 180011001'),
        ):
            with self.subTest(before=before, after=after):
                self.assertIn(before, TRACE)
                self.assertFalse(self.analyze(TRACE.replace(before, after))['verified'])
        for extra in (IDENTITY.replace('tid=52', 'tid=99'),
                      IDENTITY.replace('slide=10000', 'slide=9000'),
                      RELEASE.replace('180012000', '180011000')):
            self.assertFalse(self.analyze(TRACE + extra)['verified'])

    def test_cache_failure_is_not_a_pass(self):
        with patch.object(log, 'cache_symbols', side_effect=ValueError('UUID mismatch')):
            p = self.analyze(TRACE)
        self.assertFalse(p['verified'])
        self.assertIn('UUID mismatch', p['error'])

    def test_gates_are_conjunctive(self):
        for functional, passed, sampled in (
                (True, True, True), (True, False, True), (False, False, True),
                (True, True, False)):
            z16 = dict(functional_z16=functional, verified_z16=passed)
            with patch.object(log, 'z16', return_value=z16), patch.object(log, 'references'):
                data = log.check(TRACE if sampled else TRACE.replace(RELEASE, ''))
            self.assertEqual(data['functional_z16b'], functional and sampled)
            self.assertEqual(data['verified_z16b'], passed and sampled)
            self.assertEqual(data['verified_z16'], passed)

    def test_blend_evidence(self):
        self.assertEqual(log.blend_evidence(TRACE)['reused_gpu_pixels'],512)
        for bad in ('diff=1','bad=1','eligible=0','enabled=0','recv=3','mixed=0','vec=199'):
            key=bad.split('=')[0]
            import re
            self.assertFalse(log.blend_evidence(re.sub(key+r'=\d+',bad,TRACE))['verified'])
        self.assertFalse(log.blend_evidence(BLEND+TRACE)['verified'])


class Timings(unittest.TestCase):
    def test_clock_domains_and_all_frames(self):
        rows = log.intervals(TRACE, log.frames(TRACE))
        self.assertEqual([r['frame'] for r in rows], [101, 102])
        down = log.summarize(rows)['down']
        self.assertEqual(down['all']['frames'], 2)
        self.assertEqual(down['all']['elapsed_us'], 110000)
        self.assertEqual(down['all']['missing'], 1)
        self.assertEqual(down['slow']['frames'], 1)  # strict > 50 ms
        self.assertEqual(down['slow']['end_totals_us'],
                         dict(end_gap=60000, user=50000, kernel=3000,
                              cpu=53000, runnable_wait=1000, off=6000))
        self.assertEqual(rows[0]['until_begin'], 11000)
        self.assertEqual(rows[0]['swap'], 48000)
        self.assertEqual(rows[0]['end_gap_error'], 0)

    def test_bad_counters_do_not_remove_slow_frames(self):
        for old, new in (('same=1', 'same=0'), ('precise=1', 'precise=0'),
                         ('usr=50000', 'usr=53001'), ('runnable=54000', 'runnable=60001'),
                         ('cpu=53000', 'cpu=55000'), ('id=11 tid=52', 'id=11 tid=99'),
                         (END, ''), (END, END + END.replace('cpu=53000', 'cpu=53001'))):
            text = TRACE.replace(old, new) + END
            rows = log.intervals(text, log.frames(text))
            slow = log.summarize(rows)['down']['slow']
            self.assertEqual((slow['frames'], slow['measured'], slow['missing']), (1, 0, 1))
            self.assertIsNone(slow['end_fractions']['user'])


if __name__ == '__main__':
    unittest.main()
