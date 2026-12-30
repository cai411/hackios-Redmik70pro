import unittest
from manet_var53c37z9_log import discovery
from manet_var53c37z6_log import metal

TRACE="""manet-z6: framework=1 create=1
manet-z6: device=0 class=- name=-
manet-z9: loading
manet-z9: loaded=1 api=1 class=1
manet-z8k: create=1
manet-z9: ffi=0 info=0 chip=43051401 gmem=3145728 va=100000000 size=200000 bo=0
manet-z8k: retire=1 auto=0
manet-z9: ffi_closed=1 init
manet-z8k: create=2
manet-z9: device=NMV2MetalDevice registry=105 port_id=105 name=Qualcomm Adreno 750 (NativeMetal V2)
manet-z9: queue=NMV2CommandQueue same=1 submitted=0
manet-z8k: retire=2 auto=0
manet-z9: freed_device=1 freed_queue=1
manet-z9: done
"""


class PrivateDevice(unittest.TestCase):
    def test_scope(self):
        self.assertTrue(discovery(TRACE)['verified'])
        self.assertFalse(metal(TRACE)['native_device'])
        self.assertFalse(metal(TRACE)['triangle_pixels_ok'])

    def test_incomplete_or_changed(self):
        for line in TRACE.splitlines()[2:]:
            with self.subTest(line=line):
                self.assertFalse(discovery(TRACE.replace(line,'',1))['verified'])
        for old,new in [('bo=0','bo=1'),('same=1','same=0'),('port_id=105','port_id=9'),
                        ('registry=105 port_id=105','registry=0 port_id=0'),
                        ('submitted=0','submitted=1'),('43051401','43050a01'),
                        ('auto=0','auto=1'),('freed_device=1','freed_device=0')]:
            self.assertFalse(discovery(TRACE.replace(old,new))['verified'])

    def test_retirement_order(self):
        line='manet-z8k: retire=2 auto=0\n'
        self.assertFalse(discovery(TRACE.replace(line,'')+line)['verified'])

    def test_replay(self):
        extra='[ 5.5]: manet-z8k: retire=2 auto=0\n'
        self.assertTrue(discovery(TRACE+extra)['verified'])
        self.assertFalse(discovery(TRACE+extra.replace('auto=0','auto=1'))['verified'])
        self.assertFalse(discovery(TRACE+TRACE)['verified'])
