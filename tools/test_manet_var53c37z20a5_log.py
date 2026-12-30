import unittest
from manet_var53c37z20a5_log import trace

SAMPLE = """manet-z20: begin offscreen=828x1792 row=3328
manet-z20i: surface sid=61 bytes=5963776 layout=1 trace=1
manet-z20i: request sid=61 bytes=5963776 host=1 aligned4=1 aligned16=1 pixels=1 enabled=1
manet-z20k: import=16 sid=61 bytes=5963776
manet-z20i: import sid=61 handle=16 rc=0
manet-z18k: reserve=16 va=101438000 bytes=5963776
manet-z20i: map sid=61 handle=16 rc=0 matched=1
manet-z20: surface=61 imported=1
manet-z20k: drop=16 sid=61
manet-z10k: free=16 auto=0 live=10 refs=2
"""


class ImportTrace(unittest.TestCase):
    def test_free_between_fence_and_value(self):
        batch = ('manet-z16d: batch=1 count=2 linear=0 src=3410 sourceSid=2721 seq=8 '
                 'f=3410 sid=2721 fence')
        frame = ('manet-c30: D31 2 3410 2721 1 1 8 14344 54480 2 561 2037 3315 93 143 0 2 0 '
                 '4282048232 0 3990 26117 22086 39 485850672 485860250 485864282\n')
        free = SAMPLE.splitlines(True)[-1]
        joined = SAMPLE.replace(free, batch + free + '=14344\n') + frame
        self.assertTrue(trace(joined)['verified'])
        self.assertTrue(trace(joined.replace('\n','\r\n'))['verified'])
        for invalid in (joined+free, joined+frame, joined.replace(frame,''),
                        joined.replace('=14344','=14345'), joined.replace('f=3410','f=3411'),
                        joined.replace('sourceSid=2721','sourceSid=2719'),
                        joined.replace('3410 2721 1','3410 2719 1'),
                        joined.replace('auto=0','auto=1'), joined.replace(free,free.rstrip()),
                        joined.replace('=14344',''), joined.replace(batch,'unrelated '),
                        joined.replace('fence','fence '), joined.replace('free=16','free=17'),
                        joined.replace('manet-z20k: drop=16 sid=61\n','')+'manet-z20k: drop=16 sid=61\n'):
            self.assertFalse(trace(invalid)['verified'])

    def test_identity(self):
        self.assertTrue(trace(SAMPLE)['verified'])
        for key in ('layout', 'pixels', 'enabled', 'aligned4', 'aligned16', 'host',
                    'trace', 'matched', 'imported'):
            self.assertFalse(trace(SAMPLE.replace(key+'=1', key+'=0'))['verified'])
        for old, new in [('sid=61', 'sid=62'), ('handle=16', 'handle=17'),
                         ('bytes=5963776', 'bytes=5996544'), ('free=16', 'free=19')]:
            self.assertFalse(trace(SAMPLE.replace(old, new, 1))['verified'])

    def test_codes(self):
        bad = trace(SAMPLE.replace('rc=0', 'rc=e00002c2', 1))
        self.assertEqual(bad['import_rc'], 0xe00002c2)
        self.assertNotIn('map_rc', bad)
        bad = trace(SAMPLE.replace('rc=0 matched', 'rc=1 matched'))
        self.assertFalse(bad['verified'])
        self.assertEqual(bad['map_rc'], 1)

    def test_order(self):
        lines = SAMPLE.splitlines(True)
        for i in range(len(lines)):
            self.assertFalse(trace(''.join(lines[:i]+lines[i+1:]))['verified'])
            self.assertFalse(trace(''.join(lines[:i]+lines[i:]+[lines[i]]))['verified'])
            if i:
                self.assertFalse(trace(''.join(lines[:i-1]+lines[i-1:i+1][::-1]+lines[i+1:]))['verified'])
        self.assertFalse(trace('--- kernel message buffer ---\n'+SAMPLE)['verified'])
        self.assertFalse(trace(SAMPLE+'manet-z20: offscreen only, import unavailable test\n')['verified'])

    def test_interleaved_surface_timing(self):
        timing = ('MiniIOSurface: 3 big surfaces made, 783 us each: 699 getting the memory '
                  'and the surface, 47 mapping it for its maker; memory not kept as somebody '
                  'else had it 0 times, a piece kept longer put ')
        def insert(prefix):
            return trace(SAMPLE.replace('manet-z20i: surface',prefix+'manet-z20i: surface'))
        self.assertTrue(insert(timing)['verified'])
        frame='MiniIOMobileFramebuffer: from one frame to the next: 12 times under 10 ms, 24 pause'
        interleaved=SAMPLE.replace('manet-z20i: surface',timing[:-2]+'manet-z20i: surface')
        interleaved=interleaved.replace('manet-z20i: request',frame+'manet-z20i: request')
        self.assertTrue(trace(interleaved)['verified'])
        self.assertFalse(trace(interleaved.replace(frame,frame+'manet-z20i: wrong '))['verified'])
        self.assertFalse(insert('unrelated text ')['verified'])
        self.assertFalse(trace(SAMPLE.replace(
            'manet-z20i: surface',timing+'manet-z20i: surface').replace('pixels=1','pixels=0'))['verified'])

    def test_first_failure(self):
        for field, stage in [('layout','surface'), ('trace','trace'), ('host','host_request'),
                             ('aligned4','host_request'), ('enabled','host_request'),
                             ('aligned16','bo_import'), ('pixels','bo_import'),
                             ('matched','bo_map'), ('imported','texture')]:
            with self.subTest(field=field):
                failure = trace(SAMPLE.replace(field+'=1', field+'=0'))
                self.assertEqual(failure['stage'], stage)
                self.assertFalse(failure['verified'])
        self.assertEqual(trace(SAMPLE.split('manet-z20k: drop')[0])['stage'], 'release')
        self.assertEqual(trace(SAMPLE)['stage'], 'complete')

    def test_aligned_alias_rejected(self):
        before = SAMPLE.split('manet-z20k: import=')[0].replace('pixels=1', 'pixels=0')
        failure = trace(before+'manet-z20i: import sid=61 handle=0 rc=e00002c2\n')
        self.assertEqual(failure['stage'], 'bo_import')
        self.assertEqual(failure['import_rc'], 0xe00002c2)
        self.assertFalse(failure['original_pixels'])
        self.assertTrue(failure['aligned_16k'])
        self.assertNotIn('map_rc', failure)

    def test_no_trace_is_not_a_kernel_verdict(self):
        failure = trace('manet-z20: surface=4890 imported=0\n')
        self.assertFalse(failure['verified'])
        self.assertNotIn('import_rc', failure)
        self.assertNotIn('map_rc', failure)
