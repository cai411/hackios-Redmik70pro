import unittest

from manet_gestures import bottom, gestures, intervals


class GestureTests(unittest.TestCase):
    def test_interval_excludes_replay_and_lifts(self):
        log = ("[  302.200]: goodix: finger 0 at 720, 3100\n"
               "[  302.271]: goodix: finger 0 at 721, 2900\n"
               "goodix: event up ms=701 timeout=0\n"
               "[  304.200]: goodix: finger 0 at 720, 3100\n")
        self.assertEqual(intervals(log * 2), [71.0])

    def test_bottom_boundary(self):
        self.assertFalse(bottom(3075))
        self.assertTrue(bottom(3076))

    def test_replay_and_missing_moves(self):
        down = "goodix: event down ms=30 x=712 y=3120\n"
        move = "goodix: finger 0 at 710, 2988 (of 1440 x 3200)\n"
        up = "goodix: event up ms=701 timeout=0\n"
        log = down + up + down + move + up + down + up
        self.assertEqual(gestures(log), [(30, (701, 0, [(712, 3120), (710, 2988)]))])

    def test_incomplete_and_timeout(self):
        down = "goodix: event down ms=30 x=712 y=3120\n"
        self.assertEqual(gestures(down), [])
        self.assertEqual(gestures(down + "goodix: event up ms=210 timeout=1"),
                         [(30, (210, 1, [(712, 3120)]))])
