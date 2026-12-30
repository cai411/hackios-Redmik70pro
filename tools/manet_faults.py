"""Join retained var51a-fault events within one boot. Times are raw Mach ticks."""
import argparse
from collections import Counter
from pathlib import Path
import re
import runpy

CRASH = runpy.run_path(str(Path(__file__).with_name("manet-report.py")))["CRASH"]
FIELDS = {
    "vm": "p t at begin pc va esr prot kr map obj off ext",
    "in": "p t at ino off len fail mapkr err",
}
HEX = set("t pc va esr prot obj off len fail".split())


def pattern(kind):
    fields = []
    for key in FIELDS[kind].split():
        value = "[0-9a-f]+" if key in HEX else "-?[0-9]+"
        fields.append(f"{key}=(?P<{key}>{value})")
    extra = r"(?: site=(?P<site>[a-z_]+) bytes=(?P<bytes>\d+))?" if kind == "in" else ""
    return re.compile("manet-" + kind + ": " + " ".join(fields) + extra + r"(?=\r?\n)")


def events(text, kind):
    seen = set()
    for match in pattern(kind).finditer(text):
        if match[0] in seen:
            continue
        seen.add(match[0])
        yield {k: v if k == "site" else int(v, 16 if k in HEX else 10)
               for k, v in match.groupdict().items() if v is not None}


def report(text):
    faults = sorted(events(text, "vm"), key=lambda r: r["at"])
    pages = list(events(text, "in"))
    crashes = {(int(pid), int(pc, 16), int(far, 16) & ((1 << 56)-1), int(esr, 16)): name
               for name, pid, sig, pc, far, esr, _ in CRASH.findall(text) if sig == "10"}
    yield f"Retained VM failures {len(faults)}, APFS failures {len(pages)}, SIGBUS sites {len(crashes)}"
    if not faults and not pages:
        yield "No complete diagnostic lines. Cannot determine page-in outcome."
        return
    yield f"VM kr {dict(Counter(f['kr'] for f in faults))}"
    yield f"APFS (mapkr, errno) {dict(Counter((p['mapkr'], p['err']) for p in pages))}"
    if any("site" in p for p in pages):
        counts = Counter((p.get("site", "missing"), p.get("bytes")) for p in pages)
        yield f"Last failed allocation (site, bytes) {dict(counts)}"
    used = set()
    for f in faults:
        site = f["p"], f["pc"], f["va"], f["esr"]
        name = crashes.get(site, "-")
        region = (f"obj={f['obj']:#x} off={f['off']:#x} ext={f['ext']}"
                  if not f["map"] else f"lookup kr={f['map']}")
        yield (f"pid={f['p']} tid={f['t']:x} at={f['at']} SIGBUS={name} "
               f"pc={f['pc']:#x} va={f['va']:#x} kr={f['kr']} {region}")
        for i, p in enumerate(pages):
            if (p["p"], p["t"]) != (f["p"], f["t"]) or not f["begin"] <= p["at"] <= f["at"]:
                continue
            used.add(i)
            overlap = "unknown" if f["map"] else str(p["off"] <= f["off"] < p["off"] + p["len"])
            detail = f" site={p['site']} bytes={p['bytes']}" if "site" in p else ""
            yield (f"  same-thread candidate ino={p['ino']} at={p['at']} "
                   f"off={p['off']:#x} len={p['len']:#x} fail={p['fail']:#x} "
                   f"mapkr={p['mapkr']} errno={p['err']} offset-in-range={overlap}{detail}")
    for i, p in enumerate(pages):
        if i not in used:
            yield f"Unpaired APFS {p}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    for row in report(parser.parse_args().log.read_bytes().decode("utf-8", "replace")):
        print(row)
