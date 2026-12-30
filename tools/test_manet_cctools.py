"""Check the cctools RAM boot candidate against the original n104 payload."""
from pathlib import Path
import contextlib
import io
import runpy
import struct
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
parse = runpy.run_path(str(ROOT / "tools/repack-payload.py"))["parse"]


class KernelTest(unittest.TestCase):
    def test_touch_diagnostic_stages(self):
        power, report = [dict(parse((DIST / f"payload-cpu0x4-var51c-touch-{v}.bin").read_bytes()))
                         for v in ("power", "report")]
        self.assertEqual(power.keys(), report.keys())
        self.assertEqual({k for k in power if power[k] != report[k]}, {"kernel", "cmdline"})
        self.assertIn(b" touchscreen=-2", power["cmdline"])
        self.assertEqual(report["cmdline"], power["cmdline"].replace(
            b"loader_return_after=65", b"loader_return_after=75").replace(
            b" touchscreen=-2", b" touchscreen=-3"))
        self.assertIn(b"goodix: manet power:", power["kernel"])
        self.assertIn(b"goodix: manet report:", report["kernel"])

    def test_connect_observers(self):
        old, new = [dict(parse((DIST / f"payload-cpu0x4-{v}.bin").read_bytes()))
                    for v in ("var51b-scene", "var51c-connect")]
        self.assertEqual({k for k in old if old[k] != new[k]}, {"kernel"})
        self.assertEqual(self.layout(old["kernel"]), self.layout(new["kernel"]))
        self.assertIn(b"kept display timeline", new["kernel"])
        report = runpy.run_path(str(ROOT / "tools/manet-report.py"))["display_timing"]
        entry = "manet-connect: pid=32 step=display-link first=1 second=0 pending=1 at=21\n"
        self.assertEqual(list(report(entry * 2)),
                         ["Display PID 32 tick 21 display-link display=1 backlight=0 pending=1"])

    def test_scene_capture(self):
        data = (DIST / "xnu-var51b-scene-container-t306.log").read_bytes().decode("utf-8", "replace")
        timing = runpy.run_path(str(ROOT / "tools/manet-report.py"))["display_timing"]
        rows = list(timing(data))
        self.assertEqual(rows[0], "Display PID 32 probes 1, pending nil lookups 1, native completions 0")
        self.assertIn("tick 8412516581 probe", rows[1])
        self.assertIn("tick 11143236331 lookup", rows[2])
        self.assertIn("Queue samples 11 {'new': 0, 'cleared': 0, 'merged': 0, 'resolved': 0, 'missing': 0}", rows)
        self.assertIn("first retained seq=1200", rows[4])
        self.assertIn("ustacks: SpringBoard[655]", data)
        self.assertIn("--- loader_return_after expired ---", data)

    def test_scene(self):
        old, new = [dict(parse((DIST / f"payload-cpu0x4-{v}.bin").read_bytes()))
                    for v in ("var51a-upl-long", "var51b-scene")]
        self.assertEqual(old.keys(), new.keys())
        self.assertEqual({k for k in old if old[k] != new[k]}, {"kernel", "cmdline"})
        self.assertEqual(new["cmdline"], old["cmdline"].replace(b"manet_readback=1", b"manet_readback=2"))
        self.assertEqual(self.layout(old["kernel"]), self.layout(new["kernel"]))
        self.assertIn(b"manet-queue:", new["kernel"])
        self.assertEqual(new["kernel"], (DIST / "xnu27-scene/mach.development.bcm2837").read_bytes())

    def test_scene_trace(self):
        report = runpy.run_path(str(ROOT / "tools/manet-report.py"))["display_timing"]
        sample = ("manet-scene: pid=32 step=lookup n=0 ready=0 pending=1 at=19\n"
                  "manet-scene: pid=32 step=probe n=0 ready=0 pending=1 at=12\n"
                  "manet-queue: seq=1 set=f clr=80000001 raw=1 merged=0 found=0 at=22\n"
                  "manet-queue: seq=2 set=1 clr=0 raw=1 merged=1 found=0 at=24\n"
                  "manet-queue: seq=3 set=0 clr=0 raw=1 merged=1 found=1 at=26\n")
        rows = list(report(sample * 2))
        self.assertIn("pending nil lookups 1", rows[0])
        self.assertIn("tick 12", rows[1])
        self.assertIn("Queue samples 3 {'new': 1, 'cleared': 1, 'merged': 2, 'resolved': 1, 'missing': 1}", rows[3])

    def test_readback(self):
        report = runpy.run_path(str(ROOT / "tools/manet-report.py"))["report"]
        sample = ("[  399.001]: manet-fb: 1440x3200 stride=5760 phys=0xfc400000 "
                  "dim=256 match=256/256 lit=194 changes=156\n")
        other = sample.replace("399.", "404.").replace("match=256", "match=250").replace("changes=156", "changes=0")
        rows = list(report(sample + other + sample))
        self.assertTrue(any("exact grid matches 1/2, nonuniform grids 1/2" in s for s in rows))

    def test_panel(self):
        mixed, panel = [dict(parse((DIST / f"payload-cpu0x4-{v}.bin").read_bytes()))
                        for v in ("var50b-n104-mixed", "var51a-panel")]
        self.assertEqual(mixed.keys(), panel.keys())
        self.assertEqual({k for k in mixed if mixed[k] != panel[k]}, {"kernel", "cmdline"})
        self.assertEqual(self.layout(panel["kernel"]), self.layout(mixed["kernel"]))
        self.assertIn(b"manet-fb:", panel["kernel"])
        self.assertIn(b"manet_readback=1", panel["cmdline"])
        self.assertIn(b"loader_return_after=600 ", panel["cmdline"])

    def test_long_run_controls(self):
        base = dict(parse((DIST / "payload-cpu0x4-var51a-panel.bin").read_bytes()))
        for variant, cap in [("zone",8192), ("demand",16384)]:
            candidate = dict(parse((DIST / f"payload-cpu0x4-var51a-{variant}.bin").read_bytes()))
            self.assertEqual(candidate.keys(), base.keys())
            self.assertEqual({k for k in base if base[k] != candidate[k]}, {"kernel", "cmdline"})
            self.assertEqual(candidate["cmdline"],
                             base["cmdline"][:-1] + f" ramfs_zone_pages={cap}\0".encode())
            kernel = (DIST / f"xnu27-{variant}/mach.development.bcm2837").read_bytes()
            self.assertEqual(kernel, candidate["kernel"])
            self.assertEqual(self.layout(kernel), self.layout(base["kernel"]))
            self.assertIn(b"ramfs: single pages=", kernel)

    def test_exit_report(self):
        report = runpy.run_path(str(ROOT / "tools/liveact-report.py"))["report"]
        entry = b"errtrace: SpringBoard[42] exit status=1 on entry\n"
        frames = b"errtrace:   slide 0 lr 1234: 2345 3456\n"
        output = io.StringIO()
        with tempfile.TemporaryDirectory(dir=DIST) as tmp:
            log = Path(tmp) / "synthetic.log"
            log.write_bytes((entry + frames) * 2 + entry.replace(b"42", b"43") + b"unrelated\n" + frames)
            with contextlib.redirect_stdout(output):
                report(log, "SpringBoard")
        self.assertEqual(output.getvalue().count("exit entry"), 1)
        self.assertIn("SpringBoard[42] status=1 0x1234 <- 0x2345 <- 0x3456", output.getvalue())

    def layout(self, data):
        magic, cpu, _, kind, count, size = struct.unpack_from("<6I", data)
        self.assertEqual((magic, cpu, kind), (0xfeedfacf, 0x100000c, 2))
        end = 32 + size
        self.assertLessEqual(end, len(data))
        offset, segments, entries = 32, [], []
        for _ in range(count):
            cmd, length = struct.unpack_from("<II", data, offset)
            self.assertTrue(length >= 8 and length % 8 == 0 and offset + length <= end)
            if cmd == 25:
                self.assertGreaterEqual(length, 72)
                name, va, vs, fo, fs, _, prot = struct.unpack_from("<16s4Q2I", data, offset + 8)
                self.assertTrue(fo + fs <= len(data) and fs <= vs and va + vs < 2**64)
                segments.append((name.rstrip(b"\0"), va, vs, prot))
            elif cmd == 5:
                self.assertGreaterEqual(length, 280)
                entries.append(struct.unpack_from("<Q", data, offset + 272)[0])
            offset += length
        self.assertEqual(offset, end)
        entry, = entries
        active = [s for s in segments if s[2]]
        self.assertTrue(any(v <= entry < v + n and p & 4 for _, v, n, p in active))
        for i, (_, addr, length, _) in enumerate(active):
            self.assertEqual(addr % 16384, 0)
            if i:
                self.assertLessEqual(active[i-1][1] + active[i-1][2], addr)
        return active[0][1], [(name, p) for name, _, _, p in segments]

    def test_upl_long(self):
        old, new = [dict(parse((DIST / f"payload-cpu0x4-var51a-{v}.bin").read_bytes()))
                    for v in ("upl", "upl-long")]
        self.assertIn(b"loader_return_after=165 ", old["cmdline"])
        old["cmdline"] = old["cmdline"].replace(b"loader_return_after=165 ", b"loader_return_after=300 ")
        self.assertEqual(old, new)

    def test_upl(self):
        old, new = [dict(parse((DIST / f"payload-cpu0x4-var51a-{v}.bin").read_bytes()))
                    for v in ("transient", "upl")]
        self.assertEqual(old.keys(), new.keys())
        self.assertEqual({k for k in old if old[k] != new[k]}, {"kernel", "cmdline"})
        self.assertEqual(new["cmdline"], old["cmdline"][:-1] + b" manet_upl_retry=1\0")
        self.assertEqual(self.layout(old["kernel"]), self.layout(new["kernel"]))
        self.assertEqual(new["kernel"], (DIST / "xnu27-upl/mach.development.bcm2837").read_bytes())
        for marker in (b"manet_upl_retry\0", b"manet-frame:", b"manet-upl:"):
            self.assertIn(marker, new["kernel"])

    def test_transient(self):
        old, new = [dict(parse((DIST / f"payload-cpu0x4-var51a-{v}.bin").read_bytes()))
                    for v in ("alloc", "transient")]
        self.assertEqual(old.keys(), new.keys())
        self.assertEqual({k for k in old if old[k] != new[k]}, {"kernel", "cmdline"})
        self.assertEqual(new["cmdline"], old["cmdline"][:-1] + b" manet_apfs_transient=1\0")
        self.assertEqual(self.layout(old["kernel"]), self.layout(new["kernel"]))
        self.assertEqual(new["kernel"], (DIST / "xnu27-transient/mach.development.bcm2837").read_bytes())
        self.assertIn(b"manet_apfs_transient\0", new["kernel"])

    def test_alloc(self):
        old, new = [dict(parse((DIST / f"payload-cpu0x4-var51a-{v}.bin").read_bytes()))
                    for v in ("fault", "alloc")]
        self.assertEqual(old.keys(), new.keys())
        self.assertEqual({k for k in old if old[k] != new[k]}, {"kernel", "cmdline"})
        self.assertEqual(new["cmdline"], old["cmdline"].replace(b"manet_faults=1", b"manet_faults=2"))
        self.assertIn(b"manet_faults=2", new["cmdline"])
        self.assertEqual(self.layout(old["kernel"]), self.layout(new["kernel"]))
        self.assertEqual(new["kernel"], (DIST / "xnu27-alloc/mach.development.bcm2837").read_bytes())
        for marker in (b" site=%s bytes=%llu", b"held_data", b"mine\0", b"piece_off"):
            self.assertIn(marker, new["kernel"])

    def test_fault(self):
        old, new = [dict(parse((DIST / f"payload-cpu0x4-var51a-{v}.bin").read_bytes()))
                    for v in ("demand-early", "fault")]
        self.assertEqual(old.keys(), new.keys())
        self.assertEqual({k for k in old if old[k] != new[k]}, {"kernel", "cmdline"})
        self.assertEqual(new["cmdline"], old["cmdline"][:-1] + b" manet_faults=1\0")
        self.assertEqual(self.layout(old["kernel"]), self.layout(new["kernel"]))
        self.assertEqual(new["kernel"], (DIST / "xnu27-fault/mach.development.bcm2837").read_bytes())
        for marker in (b"manet-vm: p=", b"manet-in: p=", b"manet_faults"):
            self.assertIn(marker, new["kernel"])

    def test_payload(self):
        old, new = [dict(parse((DIST / f"payload-cpu0x4-var50b-n104-{v}.bin").read_bytes()))
                    for v in ("long", "cc")]
        self.assertEqual(old.keys(), new.keys())
        self.assertEqual({k for k in old if old[k] != new[k]}, {"kernel", "cmdline"})
        self.assertEqual(new["kernel"], (DIST / "xnu27-cctools/mach.development.bcm2837").read_bytes())
        self.assertEqual(self.layout(old["kernel"]), self.layout(new["kernel"]))
        self.assertIn(b"errtrace=SpringBoard:0:1", new["cmdline"])
        self.assertIn(b"exit status=%d on entry", new["kernel"])
        self.assertIn(b"ramfs: slab failed", new["kernel"])

    def test_mixed(self):
        cc, mixed = [dict(parse((DIST / f"payload-cpu0x4-var50b-n104-{v}.bin").read_bytes()))
                     for v in ("cc", "mixed")]
        self.assertEqual(cc.keys(), mixed.keys())
        self.assertEqual({k for k in cc if cc[k] != mixed[k]}, {"kernel", "cmdline"})
        self.assertEqual(mixed["cmdline"], cc["cmdline"][:-1] + b" ramfs_private_slabs=48\0")
        self.assertEqual(self.layout(cc["kernel"]), self.layout(mixed["kernel"]))
        self.assertEqual(mixed["kernel"], (DIST / "xnu27-mixed/mach.development.bcm2837").read_bytes())
        self.assertIn(b"ramfs_private_slabs", mixed["kernel"])


if __name__ == "__main__":
    unittest.main()
