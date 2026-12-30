"""Offline checks for the two controlled RAMFS experiments."""
import runpy
import struct
import unittest

from manet_ramfs import ALLOC, ROOT, private_slabs

parse = runpy.run_path(str(ROOT / "tools/repack-payload.py"))["parse"]


def entries(name):
    return parse((ROOT / "dist" / f"payload-cpu0x4-{name}.bin").read_bytes())


def flags(kernel, low, high, reg):
    # Independently decode the arm64 MOVZ and MOVK constants used by each path.
    a, b = [struct.unpack_from("<I", kernel, ALLOC + off)[0] for off in (low, high)]
    if (a & 0xffe0001f, b & 0xffe0001f) != (0x52800000 | reg, 0x72a00000 | reg):
        raise AssertionError("unexpected flag load")
    return ((a >> 5) & 65535) | (((b >> 5) & 65535) << 16)


class RamfsTest(unittest.TestCase):
    def test_isolated(self):
        for name, control in [("var49y-private", "var49y-probe"), ("var49x-private", "var49x"),
                              ("var49z-mid-private", "var49z-mid")]:
            with self.subTest(name=name):
                a, b = entries(control), entries(name)
                self.assertEqual([(n, v) for n, v in a if n != "kernel"],
                                 [(n, v) for n, v in b if n != "kernel"])
                old, new = dict(a)["kernel"], dict(b)["kernel"]
                self.assertEqual(len(old), len(new))
                self.assertEqual(new, private_slabs(old))
                for path in ((0x1a0, 0x1b0, 21), (0x1d8, 0x1dc, 8)):
                    self.assertEqual(flags(old, *path), 0x10040)
                    self.assertEqual(flags(new, *path), 0x8080)
                self.assertEqual(new[ALLOC+0x1e0:ALLOC+0x1e4], bytes.fromhex("15011f32"))
                clean = bytearray(new)
                for pos in (0x1a0, 0x1b0, 0x1d8, 0x1dc):
                    off = ALLOC + pos
                    clean[off:off+4] = old[off:off+4]
                self.assertEqual(clean, old)

    def test_refuse_wrong_base(self):
        with self.assertRaises(ValueError):
            private_slabs(b"unrelated build")

    def test_firmware_match(self):
        self.assertEqual(entries("var50a-comm"), entries("var50b"))
        stock = entries("var50b-n104")
        self.assertEqual([(n, b) for n, b in stock if n != "identity"], entries("var50b"))
        identity, = [b for n, b in stock if n == "identity"]
        self.assertEqual(struct.unpack_from("<4sII", identity), (b"IDNT", 1, len(identity)))
        self.assertIn(b"iPhone12,1\0", identity)
        self.assertEqual(struct.unpack_from("<III", identity, 44), (828, 1792, 2))
        long_run = entries("var50b-n104-long")
        self.assertEqual([(n, v) for n, v in long_run if n != "cmdline"],
                         [(n, v) for n, v in stock if n != "cmdline"])
        self.assertIn(b"ustacks_count=4", dict(long_run)["cmdline"])

    def test_sample_and_exit_are_not_crashes(self):
        report = runpy.run_path(str(ROOT / "tools/manet-report.py"))["report"]
        line = ("[  485.616887]: ustacks: SpringBoard[993] 1 threads, shared cache slide 0x1302c000, uptime 485.616, at 485616877\n"
                "(user/501/com.apple.SpringBoard [993]) <Notice>: exited due to exit(1), ran for 2675ms\n"
                "(system/com.apple.test [53]) <Notice>: exited due to exit(1), ran for 1ms\n")
        single = list(report(line))
        self.assertEqual(single, list(report(line * 3)))
        self.assertIn("SpringBoard crash PID/signal []", single)
        self.assertIn("SpringBoard exit(1) lifetimes in ms [2675]", single)
        self.assertIn("SpringBoard samples (PID, uptime) [('993', '485.616')]", single)
        self.assertTrue(any("exit(1) PIDs 2," in row for row in single))

    def test_replayed_capture(self):
        report = runpy.run_path(str(ROOT / "tools/manet-report.py"))["report"]
        line = ("hakios: crash backboardd[68] signal 10 pc 186724300 lr 18e31cce4 "
                "sp 3418041b0 far 1eafafed8 esr 92000007 slide 631c000\n"
                "(user/501/com.apple.backboardd [68]) <Notice>: exited due to SIGBUS\n"
                "MiniIOSurface: surf_test[42] created surface 1: 64x48\n"
                "surf_test: 85 checks, 0 failed\n"
                "[  100.123]: memory: free 23, files 22, programs 33, wired 44 (0 surfaces 0, ramfs 1)\n")
        single = list(report(line))
        self.assertEqual(single, list(report(line * 3)))
        self.assertIn("SIGBUS PIDs 1 ", single[0])
        self.assertIn("created by {'surf_test': 1}", single[-2])
        self.assertIn("0 surfaces", single[-1])


if __name__ == "__main__":
    unittest.main()
