import unittest
from manet_var53c37z20a7_log import evidence

SAMPLE="""manet-z20: surface=41 imported=1
manet-z27k: method=21 queue=3 ib=17 dst=16 sid=41 layers=3
manet-z20p: solids=3 ns=810000 stamp=8
manet-z20p: ticket=8 fence=8 reset=1 drain=1 removed=1 branch=0 irq=0
manet-z20k: paint=16 sid=41 layers=3 fence=8
manet-z27: method=21 bytes=128 rc=0 fence=8
manet-z27k: method=6 queue=3 fence=8 timeout=5000000000 retired=1
manet-z27: method=6 bytes=24 rc=0 fence=8
manet-z27: sid=41 layers=3 submit=0 us=98000
manet-z27: pixels=1483776 bad=0 padding=0 hash=a4712345
manet-z20k: drop=16 sid=41
"""

class DrawProof(unittest.TestCase):
    def test_release_after_clipped_stats(self):
        line='manet-z20k: drop=16 sid=41'
        prefix=('MiniIOMobileFramebuffer: from one frame to the next: 7 times under 10 ms, '
                '49 under 18, 5 under 26, 3 under 35, 6 longer (the longest 75 ms); '
                'half under 17 ms, 95 in 100 under 52 ms; 24 pauses')
        self.assertEqual(len(prefix),191)
        shared=SAMPLE.replace(line,prefix+line)
        proof=evidence(shared,41,16)
        self.assertTrue(proof['pixels_match'] and proof['joined_release'])
        self.assertFalse(evidence(SAMPLE,41,16)['joined_release'])
        for bad in ('x'+prefix+line,prefix[:-1]+line,prefix+' '+line,prefix+line+'0',
                    prefix+line+'\n'+line,'junk'+line,prefix+line.replace('=16','=15'),
                    prefix+line+'\n'+line.replace('=41','=42')):
            self.assertFalse(evidence(SAMPLE.replace(line,bad),41,16)['pixels_match'])

    def test_match(self):
        proof=evidence(SAMPLE,41,16)
        self.assertTrue(proof['pixels_match'])
        self.assertIsNone(proof['desktop_fps'])

    def test_missing_duplicate_or_wrong_order(self):
        lines=SAMPLE.splitlines(True)
        for i in range(len(lines)):
            self.assertFalse(evidence(''.join(lines[:i]+lines[i+1:]),41,16)['pixels_match'])
            self.assertFalse(evidence(SAMPLE+lines[i],41,16)['pixels_match'])
            if i:
                other=lines.copy()
                other[i],other[i-1]=other[i-1],other[i]
                self.assertFalse(evidence(''.join(other),41,16)['pixels_match'])

    def test_bad_result(self):
        for key in ('bad=0','padding=0','rc=0','irq=0','branch=0','fence=8','sid=41','dst=16'):
            self.assertFalse(evidence(SAMPLE.replace(key,key[:-1]+'9'),41,16)['pixels_match'])

    def test_framebuffer_overlap(self):
        tag='manet-z27: pixels='
        prefix=('MiniIOMobileFramebuffer: from one frame to the next: 9 times under 10 ms, '
                '55 under 18, 10 under 26, 3 under 35, 9 longer (the longest 88 ms); '
                'half under 17 ms, 95 in 100 under 62 ms; 21 pause')
        shared=SAMPLE.replace(tag,prefix+tag)
        verified=evidence(shared,41,16)
        self.assertTrue(verified['pixels_match'] and verified['overlap'])
        for text in (shared.replace(prefix,'[123.456]: '), shared.replace(prefix,'stray prefix '),
                     shared.replace('bad=0','bad=1'),shared.replace('2345','2345 something'),
                     shared.replace('1483776','148377'),shared+SAMPLE.splitlines(True)[9]):
            self.assertFalse(evidence(text,41,16)['pixels_match'])
