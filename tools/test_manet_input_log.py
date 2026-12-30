import unittest

from manet_input_log import summarize


class InputLogTests(unittest.TestCase):
    def test_move_stages(self):
        line = ("input: timing n=1 type=2 virtual=1 event=100 read=24100 begin=36100 end=42100\n"
                "input: timing n=2 type=2 virtual=0 event=500 read=400 begin=600 end=800\n")
        rows = list(summarize(line * 2))
        self.assertIn("read_ms=1.000 prepare_ms=0.500 dispatch_ms=0.250", rows[0])
        self.assertEqual(rows[1], "invalid timing n=2 event=500")
        self.assertEqual(rows[-1], "moves virtual=1 logged=1 dispatch_ms median=0.250 max=0.250")

    def test_register(self):
        line = "input: register round=0 type=4 opened=1 scheduled=1 attempt=48000001 end=50400001\n"
        self.assertEqual(list(summarize(line * 2)), [
            "register round=0 type=4 opened=1 wait_ms=2000.00 create_open_ms=100.00"])

    def test_distinct_deliveries(self):
        line = "hakios-touch: delivered pid=69 type=1\n"
        log = line + "[  10.000]: " + line + "[  9.000]: " + line
        self.assertEqual(list(summarize(log * 2)), [
            "counter_s=9.000 " + line.strip(), "counter_s=10.000 " + line.strip()])

    def test_replay(self):
        log = ("input: read type=1 event=100 at=24100\n"
               "input: direct post n=0 type=1 rc=0 event=100\n")
        self.assertEqual(list(summarize(log * 2)), [
            "event=100 type=1 read_delay_ms=1.00 direct rc=0"])

    def test_partial(self):
        log = ("input: read type=3 event=100 at=24100\n"
               "input: virtual post type=1 ok=0 event=200\n")
        self.assertEqual(list(summarize(log)), [
            "event=200 type=1 read_delay_ms=? virtual ok=0",
            "event=100 type=3 read without retained post"])
