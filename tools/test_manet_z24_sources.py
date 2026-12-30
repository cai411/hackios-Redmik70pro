"""Read source inputs and synthetic counters only. No compiler or device."""
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch
from manet_z23_layers import analyze, markdown
from test_manet_z23_layers import MIXED

TEXTURE = MIXED.replace('packed_rows=128','packed_rows=0') + """
manet-ca24: begins=4 invalid=0 samples=400 exact=394 pairs=197 conflicts=0 complete=1 sent=1 audited=1 rows=128 first=1024 reuse=16640 pixels=32768 chains=0 chain_ok=0 skipped=0 nomem=0 linked=0 chain_first=0 chain_reuse=0"""


class Sources(unittest.TestCase):
    def test_texture_pixels_are_not_counted_twice(self):
        from test_manet_z23_coverage import fixture
        from manet_z23_coverage import summarize
        raw=TEXTURE.replace('CA22 k submitted=1 done=1 timeout=0 pixels=828',
                            'CA22 k submitted=0 done=0 timeout=0 pixels=0').replace('seq=4','seq=3')
        d=summarize(fixture(raw),require_texture=True)
        self.assertEqual(d['fixed_width_pixels'],256*999)
        self.assertEqual(d['texture_pixels_used'],1024+16640)
        self.assertEqual(d['adopted_pixels'],4096+1024+16640)

    def test_isolated(self):
        with patch('subprocess.Popen',side_effect=AssertionError('offline only')):
            z=runpy.run_path(str(Path(__file__).with_name('manet-z24-user.py')))
            before=z['prior']['inputs']()
            parts=z['inputs']()
            self.assertEqual(before,z['prior']['inputs']())
            self.assertEqual(parts,z['inputs']())
            self.assertNotEqual(z['stage'],z['prior']['stage'])
            for k in ('pixels.o','manet-z23-abi.h'):
                self.assertEqual(parts[k],before[k])
            self.assertIn(b'8000000:850000',parts['manet-z23-link-state.inc'])
            self.assertIn(b'5500000:850000',before['manet-z23-link-state.inc'])
            self.assertIn(b'c23_dump();\n    c24_dump();\n    z24_finish();',parts['manet-z16f1-ready.inc'])
            self.assertEqual(sum(s.count(b'z24_post(') for k,s in parts.items() if k!='pixels.o'),6)
            for key in (b'c24_begin(',b'c24_end(',b'upE>=1 && upE<=3'):
                self.assertEqual(parts['display.c'].count(key),1)
            self.assertIn(b'c24_pair(fg,bg,dst,(unsigned)n)',parts['manet-z16f-render.inc'])
            ca=parts['manet-z23-client.inc']
            self.assertLess(ca.index(b'c24_pass=c23_accept()'),ca.index(b'ZB_SET(c23_ready,1)'))
            self.assertIn(b'if(c24_pass && c23_pending==2)c24_publish()',ca)
            self.assertIn(b'c24_touch_until,micros(read_at)+16667',parts['display.c'])
            self.assertIn(b'c24_cache[f->depth+b->depth-2]',parts['manet-z24-client.inc'])

    def test_texture_cache_is_not_a_direct_write(self):
        d=analyze(TEXTURE,require_texture=True)
        self.assertEqual(d['errors'],[])
        self.assertEqual(d['image_pixels'],4096)
        self.assertEqual(d['packed_pixels'],0)
        self.assertEqual(d['full_layers'],1)
        self.assertEqual(d['adopted_pixels'],analyze(MIXED)['adopted_pixels'])
        self.assertIn('逐行首次采用 1024',''.join(markdown(d)))
        rows_only=TEXTURE.replace('direct=4096 full=1','direct=0 full=0').replace('image_used=1','image_used=0')
        d=analyze(rows_only)
        self.assertFalse(d['errors'])
        self.assertFalse(d['observed_full'])

    def test_bad_telemetry(self):
        self.assertTrue(analyze(MIXED,require_texture=True)['errors'])
        for key,value in [('invalid',1),('pairs',127),('exact',255),('begins',0),
                          ('complete',0),('audited',0),('sent',0),('rows',198),('nomem',1),
                          ('pixels',32767),('chains',1),('chain_ok',1),('skipped',1),
                          ('first',1280),('reuse',16385),('reuse',16384)]:
            with self.subTest(key=key):
                left,right=TEXTURE.rsplit(' '+key+'=',1)
                bad=left+' '+key+'='+str(value)+right[len(right.split()[0]):]
                d=analyze(bad,require_texture=True)
                self.assertTrue(d['errors'])
                self.assertFalse(d['observed_full'])

    def test_odd_width_and_chain(self):
        # Two 257x64 jobs. The second consumes the first output.
        raw=TEXTURE.replace('pixels=69632','pixels=73857').replace('done=3','done=4')
        raw=raw.replace('submitted=3','submitted=4').replace('sent=4 ok=2','sent=5 ok=3')
        raw=raw.replace('seq=4 pixels=36864 audit=2','seq=5 pixels=36992 audit=3')
        raw=raw.replace('sources=8 pairs=4 queued=3 first=256','sources=10 pairs=5 queued=4 first=16448')
        raw=raw.replace('first=768','first=257').replace('first=1024','first=16705')
        raw=raw.replace('samples=400 exact=394 pairs=197','samples=700 exact=640 pairs=352')
        raw=raw.replace('complete=1 sent=1 audited=1','complete=2 sent=2 audited=2')
        raw=raw.replace('pixels=32768 chains=0 chain_ok=0','pixels=32896 chains=1 chain_ok=1')
        raw=raw.replace('linked=0 chain_first=0','linked=96 chain_first=257')
        d=analyze(raw,require_texture=True)
        self.assertEqual(d['errors'],[])
        self.assertEqual(d['texture']['chain_first'],257)
        self.assertEqual(d['full_layers'],1)
        self.assertTrue(analyze(raw.replace('linked=96','linked=63'))['errors'])


if __name__=='__main__':
    unittest.main()
