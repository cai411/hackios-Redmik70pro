"""Synthetic transcripts only. No boot or device I/O."""
import unittest
from manet_var53c37z17_log import turnip,isolate,pattern,live_transcript

TRANSCRIPT="""manet-z8k: create=2
manet-z10k: tables_released=1 remaining=0
manet-z8k: retire=2 auto=0
manet-z9: done
manet-z17: start=1
manet-z17: loaded=1 instance=0
manet-z17: enumerate=0 count=1
manet-z17: vendor=5143 chip=43051401 driver=18 api=4206592 name=Turnip Adreno (TM) 750
manet-z17: family=0 flags=7 types=1 creating=1
manet-z8k: create=3
manet-z10k: alloc=4 bytes=32768 span=32768
manet-z10k: stage=4 va=100000000 pages=8 published=0
manet-z17: logical=0
manet-z17: graphics_queue=1
manet-z10k: alloc=5 bytes=16384 span=16384
manet-z10k: stage=5 va=100008000 pages=4 published=0
manet-z17: buffer=16384 type=0 bad=0 cpu_hash=1f576dc5
manet-z10k: unmap=5 lookups=2 hash=1f576dc5
manet-z10k: free=5 auto=0 live=1 refs=1
manet-z10k: unmap=4 lookups=2 hash=abcd9999
manet-z10k: tables_released=1 remaining=0
manet-z10k: free=4 auto=0 live=0 refs=1
manet-z8k: retire=3 auto=0
manet-z17: query=2 info=2 queues=1 alloc=2 cpu=2 stage=2 unmap=2 free=2 close=1 status=1
manet-z17: finished=1 elapsed_us=21332 vk_submit=0
"""

class TestZ17(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(pattern(),'1f576dc5')
        self.assertTrue(turnip(TRANSCRIPT)['verified'])
        self.assertTrue(turnip(TRANSCRIPT.replace('\n','\r\n'))['verified'])

    def test_bad_receipts(self):
        for old,new in [('chip=43051401','chip=43050a01'),('driver=18','driver=1'),
                        ('lookups=2 hash=1f576dc5','lookups=2 hash=00000000'),
                        ('lookups=2','lookups=0'),('graphics_queue=1','graphics_queue=0'),
                        ('vk_submit=0','vk_submit=1'),('stage=2','stage=1'),
                        ('retire=3 auto=0','retire=3 auto=1'),('alloc=5','alloc=4'),
                        ('va=100008000','va=100004000'),('va=100008000','va=100200000'),
                        ('pages=4','pages=8'),('remaining=0\nmanet-z10k: free=4','remaining=1\nmanet-z10k: free=4'),
                        ('published=0','published=1'),('live=1','live=2'),('cpu_hash=1f','cpu_hash=00'),
                        ('refs=1','refs=2'),('close=1','close=0'),('types=1','types=0')]:
            with self.subTest(old=old):
                self.assertIn(old,TRANSCRIPT)
                self.assertFalse(turnip(TRANSCRIPT.replace(old,new))['verified'])

    def test_session_isolation(self):
        s=isolate(TRANSCRIPT)
        self.assertIn('manet-z8k: retire=2 auto=0',s)
        self.assertNotIn('manet-z8k: retire=3',s)
        self.assertEqual(s.count('manet-z10k: tables_released='),1)
        self.assertFalse(turnip(TRANSCRIPT+TRANSCRIPT)['verified'])

    def test_dont_count_replay(self):
        self.assertFalse(turnip('--- kernel message buffer ---\n'+TRANSCRIPT)['verified'])
        self.assertFalse(turnip(TRANSCRIPT.replace('manet-z17: logical=0','--- kept lines (1)\nmanet-z17: logical=0'))['verified'])
        self.assertFalse(turnip('manet-z9: done\n')['verified'])

    def test_live_after_snapshot(self):
        head, tail = TRANSCRIPT.split('manet-z17: loaded', 1)
        tail = 'manet-z17: loaded' + tail
        start = '--- kept lines (dtouch, hakios26, exec), again ---\n'
        end = '--- end of kept lines ---\n'
        display = '--- kept display timeline ---\n'
        stop = '--- end of kept display timeline ---\n'
        for replay in (start+TRANSCRIPT+end, start+TRANSCRIPT+end+display+TRANSCRIPT+stop):
            raw = head+replay+tail
            cleaned, spans = live_transcript(raw)
            self.assertEqual(spans, [(6, 5+replay.count('\n'))])
            self.assertEqual(cleaned.count('\n'), raw.count('\n'))
            self.assertTrue(turnip(raw)['verified'])
            self.assertTrue(turnip(raw.replace('\n','\r\n'))['verified'])
            self.assertFalse(turnip(head+replay)['verified'])
            self.assertFalse(turnip(head+replay+tail.replace('graphics_queue=1','graphics_queue=0'))['verified'])
        for replay in (start, start+end+display, start+start+end,
                       start+'--- kernel message buffer ---\n'+end,
                       start+'== PANIC: return_panic:\n'+end):
            self.assertFalse(turnip(head+replay+tail)['verified'])
