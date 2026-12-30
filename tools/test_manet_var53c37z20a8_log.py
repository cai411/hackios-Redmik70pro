from manet_var53c37z20a8_log import metrics
import unittest

class Cadence(unittest.TestCase):
    def test_offscreen_only(self):
        line='manet-z28: offscreen=120 ns=600000000 peak=7000000 late=0 wraps=2\n'
        result=metrics(line)
        self.assertEqual(result['offscreen']['mean_ms'],5)
        self.assertIsNone(result['panel_fps'])
        self.assertFalse(result['driver_windows'])
        self.assertNotIn('offscreen',metrics(line+line))
        self.assertNotIn('offscreen',metrics(line.replace('wraps=2','wraps=1')))

    def test_no_scanout_inference(self):
        line='manet-c30: desktop28 n=121 us=2000000 late18=2 driver=480000 gap=1320000 dirty=108 flips=0\n'
        r=metrics(line+line)
        self.assertEqual(len(r['driver_windows']),1)
        self.assertEqual(r['driver_windows'][0]['rate'],60)
        self.assertEqual(r['driver_windows'][0]['mean_driver_ms'],4)
        self.assertIsNone(r['panel_fps'])
