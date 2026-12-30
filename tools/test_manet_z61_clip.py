import unittest
from manet_z23_layers import analyze

CLIP="""manet-c30: CA23 k submitted=1 done=1 timeout=0 pixels=66
manet-ca23: sent=1 ok=1 failed=0 seq=1 pixels=66 audit=1 bad=0 worst=1330
manet-ca23: g=0 sources=0 pairs=0 queued=1 first=0 reuse=0 direct=0 full=0
manet-ca23: g=1 sources=0 pairs=0 queued=0 first=0 reuse=0 direct=0 full=0
manet-ca23: g=2 sources=0 pairs=0 queued=0 first=0 reuse=0 direct=0 full=0
manet-ca23: image_calls=0 image_jobs=0 image_used=0 packed_rows=0
manet-z29clip: seen=4 adjacent=1 sent=1 audited=1 hits=0 pixels=0
manet-z55: job=1 g=1 w=33 h=2 prep=500 queue=502 start=503 us=1330"""

class ClipTest(unittest.TestCase):
    def test_old_and_new(self):
        for data in (CLIP,CLIP.replace('sources=0 pairs=0 queued=1','sources=2 pairs=1 queued=1')):
            result=analyze(data)
            self.assertEqual(result['errors'],[])
            self.assertEqual(result['two_row']['area'],66)
            self.assertEqual(result['image_replies'],0)
            self.assertFalse(result['observed_full'])
            self.assertFalse(result['observed_composition'])

    def test_fail_closed(self):
        for arg,val in [('w=33','w=32'),('h=2','h=3'),('queue=502','queue=0'),
                        ('g=1 w=','g=2 w='),('audited=1','audited=0'),('job=1','job=2'),
                        ('queued=1','queued=2'),('us=1330','us=1800')]:
            self.assertTrue(analyze(CLIP.replace(arg,val))['errors'],arg)
