import csv
import runpy
from pathlib import Path
import unittest

report = runpy.run_path(str(Path(__file__).with_name("manet_faults.py")))["report"]
VM = ("manet-vm: p=32 t=ff at=120 begin=100 pc=11 va=22 esr=92000007 "
      "prot=1 kr=10 map=0 obj=beef off=10390 ext=1\n")
PAGE = "manet-in: p=32 t=ff at=110 ino=82413 off=10000 len=4000 fail=10000 mapkr=3 err=12\n"
CRASH = "hakios: crash SpringBoard[32] signal 10 pc 11 lr 0 sp 0 far 22 esr 92000007 slide 0\n"


class FaultTests(unittest.TestCase):
    def test_upl_long_capture(self):
        root = Path(__file__).resolve().parents[1]
        text = (root / "dist/xnu-var51a-upl-long-container-t306.log").read_bytes().decode("utf-8", "replace")
        summary = runpy.run_path(str(root / "tools/manet-report.py"))["report"]
        output = "\n".join(summary(text))
        self.assertIn("56/62 successful, map failures 6", output)
        self.assertIn("SpringBoard crash PID/signal [(32, 5), (669, 10)]", output)
        rows = list(runpy.run_path(str(root / "tools/manet_pagein.py"))["joined"](text))
        self.assertEqual(len(rows), 4)
        self.assertEqual([r["sigbus_name"] for r in rows], ["SpringBoard", "audiomxd", "duetexpertd", None])
        self.assertTrue(all(r["upl_kr"] == 3 for r in rows))
        self.assertEqual([int(r["length"], 16) // 1024 for r in rows], [176, 64, 48, 64])
        self.assertIn("Scheduled loader return", output)

    def test_window_report(self):
        summary = runpy.run_path(str(Path(__file__).with_name("manet-report.py")))["report"]
        line = "manet-upl: p=32 total=458752 base=0 len=458752 kr=0 err=0 at=12\n"
        frame = "manet-frame: shown=1 layers=1 graphics=1 base=2 at=20\n"
        log = line * 2 + line.replace("kr=0 err=0 at=12", "kr=3 err=12 at=15") + frame * 2
        output = "\n".join(summary(log))
        self.assertIn("1/2 successful, map failures 1", output)
        self.assertIn("Early swaps retained 1", output)

    def test_transient_offsets(self):
        root = Path(__file__).resolve().parents[1]
        data = (root / "dist/xnu-var51a-transient-container-t171.log").read_bytes()
        reader = runpy.run_path(str(root / "tools/manet_pagein.py"))
        cache = runpy.run_path(str(root / "tools/manet_sigbus.py"))["DEFAULT_DIR"]
        rows = list(reader["joined"](data.decode("utf-8", "replace")))
        with (root / "dist/var51a-transient-pagein.csv").open(encoding="utf-8") as f:
            paths = {int(r["inode"]): r["path"] for r in csv.DictReader(f)}
        for row in rows:
            row["path"] = paths[row["inode"]]
        reader["file_offsets"](rows, data, cache)
        self.assertEqual(sum(r["file_in_range"] is True for r in rows), 40)
        sb, = [r for r in rows if r["sigbus_name"] == "SpringBoard"]
        self.assertFalse(sb["in_range"])
        self.assertTrue(sb["file_in_range"])
        self.assertEqual(sb["cache_offset"], "0x1cb8c008")
        self.assertEqual(sb["upl_kr"], 3)

    def test_alloc_capture(self):
        root = Path(__file__).resolve().parents[1]
        log = root / "dist/xnu-var51a-alloc-container-t171.log"
        text = log.read_bytes().decode("utf-8", "replace")
        joined = runpy.run_path(str(root / "tools/manet_pagein.py"))["joined"]
        rows = list(joined(text))
        self.assertEqual(len(rows), 7)
        self.assertTrue(all((r["site"], r["bytes"], r["upl_kr"], r["read_errno"]) ==
                            ("held_data", 65536, 0, 12) for r in rows))
        linked = [r for r in rows if r["sigbus_name"]]
        self.assertEqual(len(linked), 6)
        self.assertTrue(all(r["vm_kr"] == 10 and r["in_range"] for r in linked))
        self.assertEqual([r["pid"] for r in rows if not r["candidates"]], [107])
        self.assertIn("== PANIC: userspace panic:", text)
        self.assertNotIn("--- loader_return_after expired ---", text)

    def test_sites(self):
        for site, size in (("mine", 65536), ("held_data", 65536), ("deflate", 1024), ("unknown", 0)):
            fields = f" site={site} bytes={size}"
            line = PAGE.rstrip() + fields + "\r\n"
            rows = list(report(VM + line + line + CRASH))
            self.assertIn(f"('{site}', {size}): 1", rows[3])
            self.assertTrue(rows[-1].endswith(fields))
        self.assertIn("Cannot determine", list(report(PAGE.rstrip() + " site=mine bytes=\n"))[-1])

    def test_var51a_capture(self):
        path = Path(__file__).resolve().parents[1] / "dist/xnu-var51a-fault-container-t171.log"
        rows = list(report(path.read_bytes().decode("utf-8", "replace")))
        self.assertEqual(rows[0], "Retained VM failures 181, APFS failures 172, SIGBUS sites 165")
        failures = [i for i, row in enumerate(rows) if row.startswith("pid=") and " kr=10 " in row]
        self.assertEqual(len(failures), 172)
        self.assertEqual(sum("SIGBUS=- " not in rows[i] for i in failures), 165)
        self.assertEqual(sum("SIGBUS=xpcproxy " in rows[i] and "off=0x10390 " in rows[i]
                             and "ino=82413 " in rows[i+1] for i in failures), 35)
        self.assertFalse(any(row.startswith("Unpaired") for row in rows))
        self.assertEqual(sum("same-thread candidate" in row for row in rows), 172)
        for i in failures:
            self.assertIn("mapkr=0 errno=12 offset-in-range=True", rows[i+1])

    def test_replay(self):
        output = list(report((VM + CRASH + PAGE)*2))
        self.assertEqual(len(output), 5)
        self.assertIn("SIGBUS=SpringBoard", output[3])
        self.assertIn("mapkr=3 errno=12 offset-in-range=True", output[4])

    def test_unrelated(self):
        for other in ("at=99", "at=121", "p=33 at=110", "t=ab at=110"):
            line = PAGE.replace("at=110", other) if other.startswith("at") else PAGE.replace(
                "p=32 t=ff at=110", "p=32 t=ab at=110" if other.startswith("t") else "p=33 t=ff at=110")
            self.assertIn("Unpaired APFS", list(report(VM + line))[-1])

    def test_lookup_and_bounds(self):
        for field, expected in (("map=1", "unknown"), ("off=14000", "False")):
            vm = VM.replace("map=0" if field.startswith("map") else "off=10390", field)
            self.assertIn("offset-in-range=" + expected, list(report(vm + PAGE))[-1])

    def test_missing_or_partial(self):
        self.assertIn("Cannot determine", list(report(CRASH + VM[:-2]))[-1])


if __name__ == "__main__":
    unittest.main()
