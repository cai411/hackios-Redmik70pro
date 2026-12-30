"""Host tests for the var53c37y y1 observation log parser."""
import unittest
from manet_var53c37y_log import parse, report

LINE = (
    "hakios26: manet-y1: install base=0x180000000 len=1073741824 slide=10000000 "
    "target=1845a0a48 w0=34001a21 w1=d503237f\n"
    "hakios26: manet-y1: protect rc=0 page=1845a0000\n"
    "hakios26: manet-y1: installed hook=102000000 restore=0\n"
    "manet-y1: armed at=500\n"
    "manet-y1: summary seen=5 stored=1 alloc=1 full=0 at=900\n"
    "manet-y1: a8 i=0 seen=1 at=700 count=256 a=0 b=0 sd=16f000000 info=16f001000 "
    "src=16f002000 stride=1440 w=23592959 h=11796479 dst=16f003000 pre=11223344,55667788,99aabbcc,ddeeff00 "
    "srcbits=7f lr=1945afc8c f1=19437e534 f2=0 f3=0 f4=0\n"
)


class Y1Log(unittest.TestCase):
    def test_parse(self):
        p = parse(LINE)
        self.assertEqual(p["install"]["slide"], 0x10000000)
        self.assertEqual(p["install"]["hook"], 0x102000000)
        self.assertEqual(p["armed"], [500])
        self.assertEqual(p["summary"][0]["seen"], 5)
        self.assertEqual(len(p["records"]), 1)
        r = p["records"][0]
        self.assertEqual((r["count"], r["w"], r["h"], r["stride"]), (256, 360, 180, 1440))
        self.assertEqual((r["w_q16"], r["h_q16"]), (23592959, 11796479))
        self.assertEqual(r["src"], 0x16F002000)
        self.assertEqual(r["dst"], 0x16F003000)
        self.assertEqual(r["pre"], [0x11223344, 0x55667788, 0x99AABBCC, 0xDDEEFF00])
        self.assertEqual(r["srcbits"], 0x7F)
        self.assertEqual(r["frames"] if "frames" in r else r["f1"], 0x19437E534)

    def test_report_without_symbols(self):
        r = report(LINE, symbolize=False)
        self.assertTrue(r["installed"])
        self.assertTrue(r["all_have_source_dest_geometry"])
        self.assertEqual(r["n_records"], 1)
        self.assertEqual(r["unique_sources"], 1)
        self.assertEqual(r["total_pixels"], 256)
        self.assertEqual(r["at_span_us"], [700, 700])

    def test_missing_hook(self):
        r = report("manet-y1: armed at=1\n", symbolize=False)
        self.assertFalse(r["installed"])
        self.assertEqual(r["n_records"], 0)


if __name__ == "__main__":
    unittest.main()
