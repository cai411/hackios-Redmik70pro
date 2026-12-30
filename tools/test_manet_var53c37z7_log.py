import unittest
from manet_var53c37z7_log import discovery, ring_positions, timing_and_ring

class TestDiscovery(unittest.TestCase):
    def test_observed_positions(self):
        self.assertEqual(ring_positions(6,389),(3388,[(60,7931),(158,7928),(256,7928),(354,7928)],3154))
        self.assertEqual(ring_positions(8,394),(4288,[(48,7907),(146,7928),(244,7928),(342,7928)],4463))

    def test_partial_logs(self):
        d={'stream_with_prime':dict(jobs={},prime_frames=[]),'onset':dict(down=[])}
        self.assertFalse(timing_and_ring('c32 done=6 restored=382',d)['ring_positions_match'])

    def test_evidence(self):
        self.assertFalse(discovery('')['verified'])
        data="""[1] manet-z7k: published chip=43051401 source=dt
hakios26: manet-z7: es=1 agx=1
manet-z7k: open=4147
manet-z7: open=0
manet-z7k: method=1 bytes=24
manet-z7k: method=15 bytes=64
manet-z7: probe=0 query=0 n=24 abi=2 flags=0 max=0:0
manet-z7: info=0 n=64 chip=43051401 gmem=300000 base=0:1000000 trap=1ffff:fffff000 ubwc=4 va_size=0:0
manet-z7: close=0
"""
        self.assertTrue(discovery(data*2)['verified'])
        for part in ('agx=1','open=0','n=64','chip=43051401','method=15','abi=2','close=0'):
            self.assertFalse(discovery(data.replace(part,'?'))['verified'])
        self.assertFalse(discovery(data+'manet-z7: open=1')['verified'])
        self.assertTrue(discovery(data.split('\n',1)[1])['client_ok'])
