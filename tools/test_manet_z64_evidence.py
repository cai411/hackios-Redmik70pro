import unittest
from manet_z64_evidence import evidence


class Evidence(unittest.TestCase):
    def test_missing_is_unknown(self):
        data = evidence('manet-z6: device=0 class=- name=-\n'
                        'manet-z9: queue=NMV2CommandQueue same=1 submitted=0\n'
                        'manet-z64: route=native device=NMV2MetalDevice data=1 pso=1 iosurface=1')
        self.assertIsNone(data['pipelines']['native']['created'])
        self.assertFalse(data['preferences']['bb'])
        self.assertEqual(data['system_device'], [('0', '-')])

    def test_route_isolation(self):
        data = evidence('manet-z64: route=native device=a data=1 pso=1 iosurface=1\n'
                        'manet-z64: route=native library=0 code=5 reason=unavailable\n'
                        'manet-z64: route=bridge device=b data=1 pso=1 iosurface=1\n'
                        'manet-z64: route=bridge library=1 image_rect_blit_lpf vs=1 fs=1 format=80 pipeline=1 code=0 reason=-')
        self.assertIs(data['pipelines']['native']['created'], False)
        self.assertIs(data['pipelines']['bridge']['created'], True)

    def test_sw_sample_is_not_a_swap(self):
        data = evidence('manet-z64: proc=sb deep=0 forced=1\n'
                        'manet-z64: proc=bb deep=-1 forced=0\n'
                        'manet-z64: swTarget=490 resolved=1 format=42475241\n'
                        'manet-z64: swap=0 BGRA=0 b3a8=0 other=0 last=00000000')
        self.assertEqual(data['preferences']['bb'][0]['deep'], -1)
        self.assertEqual(data['swaps'][0]['total'], 0)
        self.assertFalse(data['issues'])

    def test_conflicting_counters(self):
        data = evidence('manet-z64: swap=10 BGRA=10 b3a8=1 other=0 last=62336138')
        self.assertTrue(data['issues'])

    def test_seed_is_not_effective_value(self):
        data = evidence('manet-z65: proc=bb uid=501 installed=0 initial=-1 managed=0\n'
                        'manet-z64: proc=bb deep=-1 forced=0')
        self.assertEqual(data['startup']['bb'][0]['file_deep'], 0)
        self.assertEqual(data['startup']['bb'][0]['startup_deep'], -1)
        self.assertEqual(data['preferences']['bb'][0]['deep'], -1)
        self.assertFalse(data['preferences']['bb'][0]['forced'])
