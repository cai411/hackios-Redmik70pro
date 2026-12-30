import unittest
from manet_z66_evidence import discovery

LOG="""manet-c30: discovery66 es=1 name=1 class=1 bundle=1
manet-z6: device=1 class=NMV2MetalDevice name=Qualcomm Adreno 750 (NativeMetal V2)
manet-c30: default66 registry=99 same=1
manet-z9: device=NMV2MetalDevice registry=99 port_id=99 name=Qualcomm Adreno 750 (NativeMetal V2)
manet-c30: queue66 system=1 same=1 matched=1
"""


class TestDiscovery(unittest.TestCase):
    def test_device(self):
        self.assertTrue(discovery(LOG.replace('\n','\r\n'))['verified_default_queue'])

    def test_reject_unverified(self):
        for key,value in [('port_id=99','port_id=98'),('same=1','same=0'),
                          ('matched=1','matched=0'),('system=1','system=0'),
                          ('device=1','device=0'),('99','0'),('default66','other')]:
            with self.subTest(key=key):
                self.assertFalse(discovery(LOG.replace(key,value))['verified_default_queue'])
        self.assertFalse(discovery(LOG+LOG)['verified_default_queue'])
        self.assertFalse(discovery('')['verified_default_queue'])

    def test_manual(self):
        d=discovery(LOG.replace('system=1','system=0'))
        self.assertTrue(d['manual_queue'])
        self.assertFalse(d['verified_default_queue'])
