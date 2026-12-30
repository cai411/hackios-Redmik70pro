import struct
import unittest

from manet_hfi_audit import BASE, ROOT, check_image, compare_dt, queue_image


class HFIFormats(unittest.TestCase):
    def test_manet_tables(self):
        dt = (ROOT/"dump/manet.dts").read_text(encoding="utf8")
        ref = (ROOT/"ref/saskeui-ace5-52r/ios16/gpu/giulia_gpu_a750_legacy_hfi.h").read_text(encoding="utf8")
        self.assertIn("Active bin unknown", compare_dt(dt, ref))
        for key in ("gmu-freq-table", "bus-table-ddr", "gpu-pwrlevels-0", "acd-level"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare_dt(dt.replace("qcom," + key, "missing"), ref)
        with self.assertRaises(ValueError):
            compare_dt(dt, "")

    def test_reference_layouts(self):
        for n,size,first,tail in ((3,16384,4096,0),(17,73728,848,3248)):
            buf=queue_image(n)
            self.assertEqual(len(buf),size)
            self.assertEqual(struct.unpack_from("<I",buf,28)[0],BASE+first)
            self.assertEqual(check_image(buf,n),tail)
            with self.assertRaises(ValueError):
                check_image(buf,20-n)

    def test_bad_fields(self):
        for n in (3,17):
            # Table size, count, overlap, priority, ring size, write index, padding/data.
            for off in (4,16,76,32,36,68,-4):
                with self.subTest(count=n,off=off):
                    buf=queue_image(n)
                    if off==76:
                        buf[76:80]=buf[28:32]
                    else:
                        buf[off]^=1
                    with self.assertRaises(ValueError):
                        check_image(buf,n)

    def test_short_and_unknown(self):
        with self.assertRaises(ValueError):
            queue_image(4)
        for n in (3,17):
            with self.assertRaises(ValueError):
                check_image(queue_image(n)[:-4],n)
