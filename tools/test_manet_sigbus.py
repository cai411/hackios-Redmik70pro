"""Host-only regression checks for the var51a-demand-early report."""
import csv
from collections import Counter
from pathlib import Path
import re
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
LOG = DIST / "xnu-var51a-demand-early-container-t171.log"
TOOL = runpy.run_path(str(ROOT / "tools/manet_sigbus.py"))


class TestSigbus(unittest.TestCase):
    def test_replay_and_truncation(self):
        proxy = b"[7]) <Notice>: xpcproxy exited due to SIGBUS\n"
        job = b"10:00:01.013 (system/job [7]) <Notice>: exited due to SIGBUS, ran for 0ms\n"
        crash = b"tailhakios: crash A[8] signal 10 pc 101 lr 0 sp 1 far 101 esr 82000007 slide 0\n"
        parse = TOOL["parse"]
        self.assertEqual(parse(proxy)[1][7][1][2], "")
        cr, ex = parse(proxy + crash + job + crash + job)
        self.assertEqual(cr[8][0], 2)
        self.assertEqual(ex[7], (3, ("10:00:01.013", "system/job", 0)))
        with self.assertRaises(ValueError):
            parse(crash + crash.replace(b"pc 101", b"pc 303"))

    def test_mapping_holes(self):
        cls = TOOL["Cache"]
        cache = cls.__new__(cls)
        cache.starts = [1, 10]
        cache.regions = [(1, 4, 100, ".01"), (10, 14, 200, ".02")]
        self.assertEqual(cache.locate(3), (".01", 102))
        self.assertEqual(cache.locate(10), (".02", 200))
        for addr in (0, 4, 9, 14):
            self.assertIsNone(cache.locate(addr))

    def test_log(self):
        cr, ex = TOOL["parse"](LOG.read_bytes())
        self.assertEqual((len(cr), len(ex), len(cr.keys() & ex.keys())), (81, 61, 60))
        self.assertEqual(ex.keys() - cr.keys(), {255})
        self.assertNotIn(401, ex)
        self.assertEqual({row[-1] for _, row in cr.values()}, {0x1b6f4000})
        faults = Counter(TOOL["decode"](row[3]) for _, row in cr.values())
        self.assertEqual(faults, {("read", "L3"): 62, ("read", "L2"): 1,
                                  ("write", "L3"): 3, ("fetch", "L3"): 15})
        self.assertTrue(all(pc == far for _, (_, pc, far, esr, _) in cr.values() if esr == 0x82000007))

    def test_proxy_cluster(self):
        lines = LOG.read_bytes().split(b"\n")
        cr, ex = TOOL["parse"](LOG.read_bytes())
        pids = []
        for pid, (line, (name, pc, far, esr, _)) in cr.items():
            if name != "xpcproxy" or esr != 0x92000007:
                continue
            lr = int(re.search(rb" lr (\w+)", lines[line-1])[1], 16)
            x8 = int(re.search(rb" x8 (\w+)", lines[line])[1], 16)
            base = x8 - 0x940
            self.assertEqual((base % 16384, lr-base, pc-base, far-base), (0, 0x970, 0xa670, 0x10390))
            self.assertLess(ex[pid][1][2], 1000)
            pids.append(pid)
        self.assertEqual(len(pids), 15)

    def test_return_window(self):
        data = LOG.read_bytes().split(b"--- loader_return_after expired ---")[0]
        _, exits = TOOL["parse"](data)
        sb = sorted((time, pid, ms) for pid, (_, (time, job, ms)) in exits.items()
                    if job == "user/501/com.apple.SpringBoard")
        self.assertEqual(sb[-3:], [("17:43:28.555266", 538, 19170),
                                   ("17:43:28.690040", 610, 131),
                                   ("17:43:38.797680", 652, 92)])
        delays = re.findall(rb"com.apple.SpringBoard\) <Notice>: service spawn deferred by (\d+) seconds", data)
        self.assertEqual(delays, [b"10", b"20"])
        self.assertIn(b"17:43:49.910504", data[-200:])

    @unittest.skipUnless(TOOL["DEFAULT_DIR"].is_dir(), "needs the local iOS 27 cache")
    def test_csv(self):
        cache = TOOL["Cache"](TOOL["DEFAULT_DIR"])
        records = list(TOOL["rows"](*TOOL["parse"](LOG.read_bytes()), cache))
        with (DIST / "var51a-demand-early-sigbus.csv").open(encoding="utf-8", newline="") as f:
            self.assertEqual(list(csv.DictReader(f)), [{k: str(v) for k,v in r.items()} for r in records])
        self.assertEqual(len(records), 82)
        sb = [r for r in records if r["name"] == "SpringBoard"]
        self.assertEqual(Counter(r["far_part"] for r in sb), {"outside": 7, ".25.dylddata": 4, ".44": 1})
        self.assertEqual([r["pid"] for r in sb if r["access"] == "fetch"], [357])
        self.assertEqual(sum(r["far_part"] == "outside" for r in records), 51)


if __name__ == "__main__":
    unittest.main()
