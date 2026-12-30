import unittest

from manet_gmu_layout import layout
from manet_gpu_log import ao_series


def block(address, size, reserve=False, region="cache"):
    b = dict(address=hex(address), size=size, region=region)
    if reserve:
        b.update(size=0, reservation_bytes=size)
    return b


class FirmwareLayoutTests(unittest.TestCase):
    def test_reservation_rounding(self):
        summary = list(layout([block(0x4000, 4097, True), block(0x4000, 4096)]))
        self.assertIn("pages4k=2", summary[0])
        self.assertIn("candidate pages4k=36", summary[3])

    def test_outside_unrounded_extent(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            list(layout([block(0x4000, 4100, True), block(0x5000, 8)]))

    def test_candidate_collision(self):
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            list(layout([block(0x60001000, 4097, True, "noncached")]))

    def test_tcm_end(self):
        list(layout([block(0x10007ffc, 4, region="DTCM")]))
        with self.assertRaisesRegex(ValueError, "overflow"):
            list(layout([block(0x10007ffc, 8, region="DTCM")]))

    def test_ao_capture(self):
        raw = "".join(f"manet-gpu: AO sample={i} us={10*i} ticks={4294967200+192*i}\n"
                      for i in range(11))
        self.assertIn("observed_MHz=19.20000", list(ao_series(raw * 2))[-1])
        self.assertIn("Incomplete", list(ao_series(raw[10:]))[-1])
        self.assertIn("conflicting", list(ao_series(raw + raw.replace("us=10 ", "us=11 ")))[-1])
        self.assertIn("nonmonotonic", list(ao_series(raw.replace("ticks=4294967392", "ticks=1")))[-1])
