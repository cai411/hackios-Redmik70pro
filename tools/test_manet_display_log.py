import unittest

from manet_display_log import summarize


class DisplayLogTests(unittest.TestCase):
    def test_console_replay_and_counter_order(self):
        log = ("manet-first: shown=1 layers=1 at=48000000\n"
               "hakios26: manet-scene: pid=32 step=probe n=0 ready=0 pending=1 at=24000000\n"
               "manet-fb: skipped graphics=0 flips=0 boot=1\n")
        lines = list(summarize(log * 2))
        self.assertEqual(len(lines), 3)
        self.assertIn("counter_s=1.000 manet-scene:", lines[0])
        self.assertIn("counter_s=2.000 manet-first:", lines[1])
        self.assertIn("skipped", lines[2])

    def test_crash_slide(self):
        log = "hakios: crash SpringBoard[32] signal 5 pc 228d1f0ec lr 228d1f0ec slide 11bc000\n"
        self.assertEqual(list(summarize(log * 2)), ["SpringBoard pid=32 signal=5 cache_pc=0x227b630ec"])
