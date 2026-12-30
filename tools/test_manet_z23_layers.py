"""Synthetic, offline CA23 accounting tests. Never contact a device."""
import unittest

from manet_z23_layers import analyze, markdown, report

EMPTY = """manet-c30: CA23 k submitted=0 done=0 timeout=0 pixels=0
manet-c30: CA22 k submitted=0 done=0 timeout=0 pixels=0
manet-ca23: sent=0 ok=0 failed=0 seq=0 pixels=0 audit=0 bad=0 worst=0
manet-ca23: g=0 sources=0 pairs=0 queued=0 first=0 reuse=0 direct=0 full=0
manet-ca23: g=1 sources=0 pairs=0 queued=0 first=0 reuse=0 direct=0 full=0
manet-ca23: g=2 sources=0 pairs=0 queued=0 first=0 reuse=0 direct=0 full=0
manet-ca23: image_calls=0 image_jobs=0 image_used=0 packed_rows=0"""
MIXED = """manet-c30: CA23 k submitted=3 done=3 timeout=1 pixels=69632
manet-c30: CA22 k submitted=1 done=1 timeout=0 pixels=828
manet-ca23: sent=4 ok=2 failed=2 seq=4 pixels=36864 audit=2 bad=0 worst=40500
manet-ca23: g=0 sources=8 pairs=4 queued=3 first=256 reuse=0 direct=4096 full=1
manet-ca23: g=1 sources=2 pairs=1 queued=1 first=768 reuse=256 direct=0 full=0
manet-ca23: g=2 sources=0 pairs=0 queued=0 first=0 reuse=16384 direct=0 full=0
manet-ca23: image_calls=3 image_jobs=1 image_used=1 packed_rows=128"""


def panel(layers):
    rows = []
    for phase in range(2, 10):
        done = 100000 + phase * 20000
        n = layers if phase == 4 else 1
        # The command count may include one extra diagnostic draw.
        rows.append(f'manet-c30: D31 {phase} {phase+9} 23 1 {n} {phase} {14336+phase} '
                    f'4608000 2 320 2000 2560 450 143 0 16 0 1701 0 3840 20000 16000 '
                    f'100 {done-15000} {done-4000} {done}')
    return '\n' + '\n'.join(rows + ['manet-c30: D32 records=8 lost=0'])


class LayerTest(unittest.TestCase):
    def test_cross_task_counts_and_width(self):
        line = '\nmanet-z48: saved=1 unique=1 hits=2 pixels=512 alpha=100 down=1 span=121'
        trail = '\nmanet-z51: rows=2 chain=1 area=256 transparent=4 forward=1 final=256 stack=1 fixed=2 busy=0'
        data = analyze(MIXED+line+trail)
        self.assertNotIn('variable transparent spans',data['errors'])
        self.assertNotIn('cross-task rows',data['errors'])
        for wrong in ('transparent=0','stack=2','final=257'):
            import re
            invalid=re.sub(wrong.split('=')[0]+r'=\d+',wrong,trail)
            self.assertIn('cross-task rows',analyze(MIXED+line+invalid)['errors'])

    def test_transparent_spans_require_gpu_rows_and_mixed_pixels(self):
        line = '\nmanet-z48: saved=1 unique=1 hits=2 pixels=382 alpha=100 down=1 span=121'
        reason = 'variable transparent spans'
        self.assertNotIn(reason, analyze(MIXED+line)['errors'])
        self.assertIn(reason, analyze(EMPTY+line)['errors'])
        self.assertIn(reason, analyze(MIXED+line.replace('alpha=100','alpha=1'))['errors'])
        self.assertIn(reason, analyze(MIXED+line.replace('pixels=382','pixels=512'))['errors'])
        chain = '\nmanet-z49: first=191 reuse=191 tasks=2 links=1 area=191 pad=65'
        self.assertNotIn('span chain', analyze(MIXED+line+chain)['errors'])
        self.assertIn('span chain', analyze(MIXED+line+chain.replace('links=1','links=3'))['errors'])
        self.assertIn('span chain', analyze(MIXED+line+chain.replace('first=191','first=192'))['errors'])

    def test_translated_visible_area(self):
        capture = (EMPTY.replace('CA23 k submitted=0 done=0 timeout=0 pixels=0',
                                 'CA23 k submitted=1 done=1 timeout=0 pixels=42771')
                   .replace('sent=0 ok=0 failed=0 seq=0 pixels=0 audit=0',
                            'sent=1 ok=1 failed=0 seq=1 pixels=42771 audit=1')
                   .replace('g=0 sources=0 pairs=0 queued=0', 'g=0 sources=2 pairs=1 queued=1')
                   + '\nmanet-z41: trials=1 geometry=1 valid=1 busy=0 skipped=0 jobs=1 ok=1 mixed=1 equal=1 changed=0 hits=53 pixels=42771 diff=0 whole=0 elapsed=11912'
                   + '\nmanet-z52: area=42771 partial=1 complete=1 solid=0 full=0 nonquad=0 mask=0 format=0 size=0 kind=0 xy=0 uv=0 clip=0 small=0')
        result = analyze(capture)
        self.assertFalse(result['errors'])
        self.assertEqual(result['polygon_blend_pixels'], 807*53)
        self.assertFalse(result['observed_full'])
        self.assertIn('rectangle area', analyze(capture.replace('partial=1','partial=0'))['errors'])
        self.assertIn('rectangle classification', analyze(capture.replace('xy=0','xy=1'))['errors'])

    def test_operand_coverage(self):
        capture = (EMPTY.replace('CA23 k submitted=0 done=0 timeout=0 pixels=0',
                                 'CA23 k submitted=1 done=1 timeout=0 pixels=42771')
                   .replace('sent=0 ok=0 failed=0 seq=0 pixels=0 audit=0',
                            'sent=1 ok=1 failed=0 seq=1 pixels=42771 audit=1')
                   .replace('g=0 sources=0 pairs=0 queued=0', 'g=0 sources=2 pairs=1 queued=1')
                   + '\nmanet-z41: trials=1 geometry=1 valid=1 busy=0 skipped=0 jobs=1 ok=1 mixed=1 equal=1 changed=0 hits=53 pixels=42771 diff=0 whole=0 elapsed=11912'
                   + '\nmanet-z52: area=42771 partial=1 complete=1 solid=0 full=0 nonquad=0 mask=0 format=0 size=0 kind=0 xy=0 uv=0 clip=0 small=0')
        capture += '\nmanet-z53: multi=2 special=0 surface=0 other=0 fmt1=0 unknown=2 singleton=2 rect=2 missing=0 opaqueOrEmpty=0 saved=2 uniform=1 repeat=1 sent=1 used=42771 busy=0'
        capture += '\nmanet-z53: multiCalls=106 specialCalls=0 surfaceCalls=0 otherCalls=0 outside=0'
        self.assertFalse(analyze(capture)['errors'])
        self.assertIn('operand adoption',analyze(capture.replace('used=42771','used=42772'))['errors'])
        self.assertIn('operand coverage',analyze(capture.replace('missing=0','missing=1'))['errors'])

        capture = capture.replace('diff=0','diff=1').replace('complete=1','complete=0')
        capture += '\nmanet-z54: fg=1 bg=0 both=0 same=32 changed=3 partial=1 used=32 cpu=3'
        for k in range(4):
            capture += f'\nmanet-z54: class={k} count=3 opened=1 over=2 otherOffset=1 varied=0'
        self.assertFalse(analyze(capture)['errors'])
        self.assertIn('operand differences',analyze(capture.replace('both=0','both=1'))['errors'])
        self.assertIn('partial writeback',analyze(capture.replace('cpu=3','cpu=0'))['errors'])
        self.assertIn('blend operators',analyze(capture.replace('opened=1','opened=4'))['errors'])

    def test_bucket_conflict_is_not_a_swap(self):
        capture = EMPTY + '\nmanet-ca24: begins=0 invalid=0 samples=4 exact=4 pairs=2 conflicts=1 complete=0 sent=0 audited=0 rows=0 first=0 reuse=0 pixels=0 chains=0 chain_ok=0 skipped=0 nomem=0 linked=0 chain_first=0 chain_reuse=0'
        self.assertIn('swap boundaries',analyze(capture)['errors'])
        capture += '\nmanet-z26: bucket samples=4 exact=4 pairs=2 jobs=0 hits=0'
        self.assertEqual(analyze(capture)['bucket_conflicts'],1)
        self.assertFalse(analyze(capture)['errors'])
        self.assertIn('swap boundaries',analyze(capture.replace('pairs=2 jobs','pairs=1 jobs'))['errors'])
        self.assertIn('swap boundaries',analyze(capture.replace('invalid=0','invalid=1'))['errors'])

    def test_nearest_coverage_is_not_blending(self):
        capture = (EMPTY.replace('CA23 k submitted=0 done=0 timeout=0 pixels=0',
                                 'CA23 k submitted=1 done=1 timeout=0 pixels=1483776')
                   .replace('sent=0 ok=0 failed=0 seq=0 pixels=0 audit=0',
                            'sent=1 ok=1 failed=0 seq=1 pixels=1483776 audit=1')
                   .replace('g=0 sources=0 pairs=0 queued=0', 'g=0 sources=2 pairs=1 queued=1')
                   + '\nmanet-z41: trials=1 geometry=1 valid=1 busy=0 skipped=0 jobs=1 ok=1 mixed=0 equal=1 changed=0 hits=0 pixels=1483776 diff=0 whole=1 elapsed=11912'
                   + '\nmanet-z46: tables=1 mode=1 blend=0 calls=1792 direct=1792 same=1792 pixels=1483776 n0=1792 n1=0 n2=0 n3=0')
        result = analyze(capture)
        self.assertFalse(result['errors'])
        self.assertEqual(result['polygon_copy_pixels'], 828*1792)
        self.assertEqual(result['polygon_blend_pixels'], 0)
        self.assertFalse(result['observed_full'])
        self.assertIn('nearest copies', analyze(capture.replace('same=1792','same=1791'))['errors'])
        self.assertIn('polygon adoption', analyze(capture.split('\nmanet-z46')[0])['errors'])

    def test_live_callback_accounting(self):
        capture = (EMPTY.replace('CA23 k submitted=0 done=0 timeout=0 pixels=0',
                                 'CA23 k submitted=2 done=2 timeout=0 pixels=382')
                   .replace('sent=0 ok=0 failed=0 seq=0 pixels=0 audit=0',
                            'sent=2 ok=2 failed=0 seq=2 pixels=382 audit=2')
                   .replace('g=0 sources=0 pairs=0 queued=0', 'g=0 sources=4 pairs=2 queued=2')
                   + '\nmanet-z36: mixed=5 attempt=2 ok=2 applied=1 reject=1 area=382 used=191 delay=1250 limit=0')
        data = analyze(capture)
        self.assertFalse(data['errors'])
        self.assertEqual(data['image_replies'], 0)
        self.assertEqual(data['live']['used'], 191)
        self.assertFalse(data['observed_full'])
        self.assertIn('live area', analyze(capture.replace('used=191','used=382'))['errors'])

    def assertRejected(self, text):
        d = analyze(text)
        self.assertTrue(d['errors'])
        self.assertFalse(d['observed_composition'])
        self.assertFalse(d['observed_full'])
        self.assertIn('未通过', '\n'.join(markdown(d)))

    def test_empty(self):
        d = analyze(EMPTY)
        self.assertEqual(d['errors'], [])
        self.assertEqual(d['adopted_pixels'], 0)
        self.assertFalse(d['observed_full'])
        self.assertFalse(d['observed_composition'])
        self.assertIsNone(d['panel_multilayer_swaps'])

    def test_shared_and_late(self):
        d = analyze(MIXED.replace('\n', '\r\n'))
        self.assertEqual(d['errors'], [])
        self.assertEqual(d['new_pixels'], 5120)
        self.assertEqual(d['reused_pixels'], 16640)
        self.assertEqual(d['adopted_pixels'], 21760)
        self.assertEqual(d['image_replies'], 1)
        self.assertEqual(d['image_pixels'], 4096)
        self.assertEqual(d['packed_pixels'], 32768)
        self.assertEqual(d['packed_batches'], 1)
        self.assertEqual(d['full_layers'], 1)
        self.assertTrue(d['observed_composition'])
        self.assertTrue(d['observed_full'])
        self.assertIn('5,120', '\n'.join(markdown(d)))

    def test_failed_only(self):
        t = EMPTY.replace('sent=0 ok=0 failed=0','sent=1 ok=0 failed=1')
        t = t.replace('sources=0 pairs=0 queued=0','sources=2 pairs=1 queued=1',1)
        d = analyze(t)
        self.assertEqual(d['errors'], [])
        self.assertFalse(d['observed_composition'])
        self.assertEqual(d['adopted_pixels'], 0)

    def test_rows_only(self):
        d = analyze(MIXED.replace('direct=4096 full=1','direct=0 full=0').replace('image_used=1','image_used=0'))
        self.assertEqual(d['errors'], [])
        self.assertTrue(d['observed_composition'])
        self.assertFalse(d['observed_full'])

    def test_packed_output_never_proves_whole_layers(self):
        t = MIXED.replace('direct=4096 full=1','direct=0 full=0').replace('pixels=36864','pixels=65536')
        t = t.replace('pixels=69632','pixels=98304').replace('image_calls=3 image_jobs=1 image_used=1 packed_rows=128',
                    'image_calls=0 image_jobs=0 image_used=0 packed_rows=256')
        d = analyze(t)
        self.assertEqual(d['errors'], [])
        self.assertEqual(d['image_pixels'], 0)
        self.assertEqual(d['image_replies'], 0)
        self.assertEqual(d['packed_batches'], 2)
        self.assertEqual(d['gpu_first_pixels'], 1024)
        self.assertFalse(d['observed_full'])
        self.assertIn('完整写回 0 次', '\n'.join(markdown(d)))

    def test_unreturned_image(self):
        t = MIXED.replace('direct=4096 full=1', 'direct=0 full=0').replace('image_used=1', 'image_used=0')
        self.assertEqual(analyze(t)['image_replies'], 1)
        self.assertFalse(analyze(t)['observed_full'])
        self.assertRejected(t.replace('image_jobs=1', 'image_jobs=0'))

    def test_all_computed_none_adopted(self):
        d = analyze(MIXED.replace('direct=4096 full=1','direct=0 full=0')
                    .replace('first=256','first=0').replace('first=768','first=0')
                    .replace('reuse=256','reuse=0').replace('reuse=16384','reuse=0')
                    .replace('image_used=1','image_used=0'))
        self.assertEqual(d['errors'], [])
        self.assertFalse(d['observed_composition'])
        self.assertEqual(d['adopted_pixels'], 0)

    def test_panel_separate(self):
        self.assertEqual(analyze(MIXED + panel(1))['panel_multilayer_swaps'], 0)
        d = analyze(EMPTY + panel(2))
        self.assertFalse(d['observed_full'])
        self.assertEqual(d['panel_multilayer_swaps'], 1)
        for what in (panel(1).replace('lost=0','lost=1'), panel(2).replace('14338','14339')):
            d = analyze(MIXED + what)
            self.assertTrue(d['observed_full'])
            self.assertIsNone(d['panel_multilayer_swaps'])

    def test_incomplete(self):
        for line in MIXED.splitlines():
            with self.subTest(line=line):
                self.assertRejected(MIXED+'\n'+line)
                self.assertRejected(MIXED.replace(line,''))
        for broken in ('', MIXED.replace('g=0','g=5'), MIXED.replace('pairs=1','pairs=-1'),
                       MIXED.replace('bad=0','bad=4294967296'),MIXED+'\nmanet-ca23: unfinished'):
            self.assertRejected(broken)

    def test_inconsistent(self):
        for before, after in [('seq=4','seq=5'), ('seq=4','seq=1'), ('audit=2','audit=1'),
                              ('submitted=1','submitted=94'), ('queued=1','queued=0'),
                              ('timeout=1','timeout=2'), ('failed=2','failed=1'),
                              ('done=3','done=1'), ('first=768','first=32768'),
                              ('pixels=69632','pixels=36864'), ('pixels=36864','pixels=9999999'),
                              ('bad=0','bad=1'), ('pairs=4','pairs=2'), ('full=1','full=0'),
                              ('image_used=1','image_used=0'), ('image_jobs=1','image_jobs=2 image_jobs=1'),
                              ('image_calls=3','image_calls=0'), ('packed_rows=128','packed_rows=129'),
                              ('packed_rows=128','packed_rows=0'), ('first=768','first=767'),
                              ('sources=8','sources=7'), ('sources=8','sources=6'),
                              ('direct=4096','direct=0'), ('full=1','full=3')]:
            with self.subTest(before=before,after=after):
                self.assertRejected(MIXED.replace(before,after))

    def test_invalid_version(self):
        with self.assertRaises(ValueError):
            report('z22d')


if __name__ == '__main__':
    unittest.main()
