import unittest
from manet_var53c37v_log import trace


class FrameCoverage(unittest.TestCase):
    def test_late_first_submit(self):
        row = ("desk37 p=2 n=12 k=1 dt=123 done=40\n"
               "mixV n=1 f=12 sid=3 slot=0 fence=14337 bg=4 out=5 changed=6 bad=0 guard=0 "
               "kick=1000 retired=2000 ready=3000\n"
               "showV n=1 f=12 sid=3 used=1 read=16 bad=0 take=5 done=40\n")
        log = "desk37 p=2 n=11 k=0 dt=10 done=9\n" + row
        stream = trace(log + log, extended=True)
        self.assertEqual(stream["accepted"], 1)
        self.assertEqual(stream["skipped"], 0)
        self.assertFalse(stream["verified"])
        self.assertEqual(stream["coverage"], dict(recorded=2, used=1, first_submit_frame=12,
                         before_first=1, uncovered=[dict(frame=11, phase=2, k=0, submitted=False)]))
        failed = trace(log.replace("used=1", "used=0"), extended=True)
        self.assertEqual(failed["coverage"]["used"], 0)
        self.assertTrue(failed["coverage"]["uncovered"][1]["submitted"])

    def test_no_jobs(self):
        coverage = trace("desk37 p=2 n=10 k=1 dt=5 done=6", extended=True)["coverage"]
        self.assertEqual(coverage["recorded"], 1)
        self.assertIsNone(coverage["before_first"])
        self.assertIsNone(coverage["first_submit_frame"])
