import unittest
from unittest.mock import patch

import manet_var53c37z3_log as z3


ROW = """manet-z2: source w=245 h=176 stride=256 packed=0 x0=26167 y0=19449 x1=47519 y1=19449
manet-z3: crop x=8 w=230
manet-z2: native seq=2427 mode=0 min=11 max=216 frac=256 model_diff=0 first=4bf95e37 last=4bf9b19f
manet-z2: range span=205 levels=121
manet-z2: stage rc=0 err=0 bytes=42528
manet-z2: filter full=1214 flat=59 invalid=0
manet-z2: done calls=77860 mode=0 nonflat=1155 reject=0 state=3
manet-z2: input model_diff=0 frac=256 min=11 max=216
manet-z2: row pixels=256 batches=4 diff=21 bad=0 max=1 guard=0 unwritten=0 elapsed_ns=9000000
"""
PLAN = 'manet-z3: plan rects=2 singles=1 max_q8_milli=1000 plan_ns=50000 repeats=7\n'
RUNS = [
    f'manet-z3: run id={i} rects=2 batches=1 wraps=0 diff=20 bad=0 max=1 guard=0 '
    f'unwritten=0 point_diff=4 point_max=2 elapsed_ns={i*100000}\n' for i in range(1, 8)]
EDGES='manet-z3: edges count=0 col0=0 col1=0\n'
GEOM=('manet-z3: rect id=0 first=0 last=254 left=24205 right=45301 y=19449 err=1000\n'
      'manet-z3: rect id=1 first=255 last=255 left=45471 right=45471 y=19449 err=0\n')
S = ROW + PLAN + EDGES + GEOM + ''.join(RUNS)


class Merged(unittest.TestCase):
    def report(self, s, stream=True):
        with patch.object(z3.z2, 'check', return_value=dict(verified_w=stream, other='kept')):
            return z3.check(s)

    def test_same_row_double_log(self):
        report = self.report(S + S)
        self.assertTrue(report['verified_z3'])
        self.assertEqual(report['other'], 'kept')
        row = report['scanline']
        self.assertEqual(row['layout']['x0'], 26167)
        self.assertEqual(row['native']['first'] & 65535, 24119)
        merged = report['merged']
        self.assertEqual(len(merged['runs']), 7)
        self.assertEqual(merged['median_ns'], 400000)
        self.assertEqual(merged['plan_plus_median_ns'], 450000)
        self.assertAlmostEqual(merged['plan_plus_median_over_point'], .05)
        self.assertTrue(merged['faster_with_plan'])

    def test_no_speed_gate(self):
        slower = S.replace('elapsed_ns=9000000', 'elapsed_ns=440000')
        r = self.report(slower)
        self.assertTrue(r['verified_z3'])
        self.assertFalse(r['merged']['faster_with_plan'])
        self.assertFalse(self.report(S, False)['verified_z3'])

    def test_logged_geometry(self):
        base = S.replace(GEOM,'').replace('rects=2', 'rects=1').replace('singles=1', 'singles=0')
        rect = 'manet-z3: rect id=0 first=0 last=255 left=24205 right=45385 y=19449 err=1000\n'
        self.assertTrue(self.report(base + rect + rect)['verified_z3'])
        for a,b in [('last=255','last=254'), ('first=0','first=1'), ('left=24205','left=24119'),
                    ('right=45385','right=45471'), ('y=19449','y=19448'), ('err=1000','err=900')]:
            with self.subTest(key=a):
                self.assertFalse(self.report(base + rect.replace(a,b))['verified_z3'])
        self.assertFalse(self.report(S + rect)['verified_z3'])

    def test_uncropped(self):
        s = S.replace('w=245', 'w=230').replace('crop x=8', 'crop x=0')
        s = s.replace('x0=26167', 'x0=24119').replace('x1=47519', 'x1=45471')
        self.assertTrue(self.report(s)['verified_z3'])

    def test_edge(self):
        rects=('manet-z3: rect id=0 first=0 last=1 left=59136 right=59392 y=19449 err=0\n'
               'manet-z3: rect id=1 first=2 last=255 left=50 right=45433 y=19449 err=1000\n')
        s=S.replace(GEOM,rects).replace('singles=1','singles=0').replace('x0=26167','x0=2048')
        s=s.replace('first=4bf95e37','first=4bf90000').replace('edges count=0','edges count=1')
        self.assertTrue(self.report(s)['verified_z3'])
        for k in ['col0=0','edges count=1','left=59136','id=1 first=2']:
            self.assertFalse(self.report(s.replace(k,k+'9'))['verified_z3'])
        for k in [GEOM, EDGES]:
            self.assertFalse(self.report(S.replace(k,''))['verified_z3'])

    def test_invalid_native_or_crop(self):
        for a,b in [('crop x=8', 'crop x=9'), ('crop x=8', 'missing x=8'),
                    ('crop x=8 w=230', 'crop x=8 w=228'), ('w=245', 'w=237'),
                    ('stride=256', 'stride=200'), ('packed=0', 'packed=1'),
                    ('x0=26167', 'x0=25167'), ('last=4bf9b19f', 'last=4bf9b1a0'),
                    ('y1=19449','y1=19448'), ('levels=121','levels=2'),
                    ('model_diff=0','model_diff=1'), ('batches=4','batches=2')]:
            with self.subTest(change=(a,b)):
                self.assertFalse(self.report(S.replace(a,b))['verified_z3'])

    def test_reject_conflicts(self):
        for extra in [PLAN.replace('50000', '50001'), RUNS[0].replace('100000','100001'),
                      'manet-z3: crop x=5 w=230\n', 'manet-z3: run id=1 rects=2\n',
                      'manet-z3: failed\n', RUNS[6].replace('id=7', 'id=8')]:
            with self.subTest(extra=extra):
                self.assertFalse(self.report(S+extra)['verified_z3'])
        missing = self.report(S.replace(RUNS[5], ''))
        self.assertFalse(missing['verified_z3'])
        self.assertIsNone(missing['merged']['median_ns'])

    def test_reject_invalid_draw(self):
        for a,b in [('plan rects=2','plan rects=3'), ('singles=1','singles=3'),
                    ('max_q8_milli=1000','max_q8_milli=1001'), ('repeats=7','repeats=6'),
                    ('id=1','id=0'), ('batches=1','batches=2'), ('diff=20','diff=257'),
                    ('max=1 ','max=3 '), ('bad=0 max=1 guard=0 unwritten=0 point_diff','bad=1 max=1 guard=0 unwritten=0 point_diff'),
                    ('guard=0 unwritten=0 point_diff','guard=1 unwritten=0 point_diff'),
                    ('unwritten=0 point_diff','unwritten=1 point_diff'),
                    ('point_max=2','point_max=3'), ('point_diff=4','point_diff=0'),
                    ('elapsed_ns=100000','elapsed_ns=0')]:
            with self.subTest(change=(a,b)):
                self.assertFalse(self.report(S.replace(a,b,1))['verified_z3'])
        self.assertFalse(self.report(S.replace('rects=2', 'rects=9'))['verified_z3'])
