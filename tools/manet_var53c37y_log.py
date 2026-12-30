"""Parse var53c37y (y1) native CA A8 sampler observation lines and symbolize stacks."""
import argparse
import json
import re
from bisect import bisect_right
from collections import Counter
from pathlib import Path

from manet_sigbus import Cache, cache_symbols

DEFAULT_CACHE = Path(r"D:\ios\work\image-tree-lcl-candidate-var47\dyldc")
ADDR_KEYS = ("sd", "info", "src", "dst", "lr", "f1", "f2", "f3", "f4")
INT_KEYS = ("at", "seen", "count", "a", "b", "w", "h", "stride")


def parse(text):
    install = None
    armed = []
    summary = []
    records = []
    for line in text.splitlines():
        if "manet-y1: install base=" in line:
            m = re.search(r"install base=(?:0x)?([0-9a-f]+) len=(\d+) slide=(?:0x)?([0-9a-f]+) target=(?:0x)?([0-9a-f]+) w0=([0-9a-f]+) w1=([0-9a-f]+)", line)
            if m:
                install = dict(base=int(m[1], 16), len=int(m[2]), slide=int(m[3], 16),
                               target=int(m[4], 16), w0=int(m[5], 16), w1=int(m[6], 16))
        elif "manet-y1: protect rc=" in line:
            m = re.search(r"protect rc=(-?\d+)", line)
            if m and install is not None:
                install["protect_rc"] = int(m[1])
        elif "manet-y1: installed hook=" in line:
            m = re.search(r"installed hook=([0-9a-f]+) restore=(-?\d+)", line)
            if m and install is not None:
                install["hook"] = int(m[1], 16)
                install["restore"] = int(m[2])
        elif "manet-y1: unexpected cache" in line:
            if install is not None:
                install["unexpected_cache"] = True
        elif "manet-y1: armed at=" in line:
            m = re.search(r"armed at=(\d+)", line)
            if m:
                armed.append(int(m[1]))
        elif install is None and "cacheT base=" in line:
            # Early y1 install lines can be lost in the console flood; the kernel
            # cache probe prints the same runtime slide later in the log.
            m = re.search(r"cacheT base=([0-9a-f]+) slide=([0-9a-f]+)", line)
            if m:
                install = dict(base=int(m[1], 16), slide=int(m[2], 16), source="kernel cacheT")
        elif "manet-y1: summary " in line:
            m = re.search(r"summary seen=(\d+) stored=(\d+) alloc=(\d+) full=(\d+)(?: ups=(\d+))? at=(\d+)", line)
            if m:
                summary.append(dict(seen=int(m[1]), stored=int(m[2]), alloc=int(m[3]), full=int(m[4]),
                                    ups=int(m[5]) if m[5] is not None else None, at=int(m[6])))
        elif "manet-y1: a8 " in line:
            body = line.split("manet-y1: a8 ", 1)[1]
            tok = dict(re.findall(r"(\w+)=([0-9a-fA-F]+(?:,[0-9a-fA-F]+)*)", body))
            if not tok:
                continue
            r = {}
            for k in INT_KEYS:
                if k in tok:
                    r[k] = int(tok[k])
            for k in ADDR_KEYS:
                if k in tok:
                    r[k] = int(tok[k], 16)
            if "srcbits" in tok:
                r["srcbits"] = int(tok["srcbits"], 16)
            if "pre" in tok:
                r["pre"] = [int(v, 16) for v in tok["pre"].split(",")]
            if "i" in tok:
                r["i"] = int(tok["i"])
            # SamplerData's max-x/max-y fields are Q16 fixed-point bounds:
            # (width << 16) - 1; recover the integer pixel dimensions.
            if "w" in r:
                r["w_q16"] = r["w"]
                r["w"] = (r["w"] + 1) >> 16
            if "h" in r:
                r["h_q16"] = r["h"]
                r["h"] = (r["h"] + 1) >> 16
            records.append(r)
    return dict(install=install, armed=armed, summary=summary, records=records)


def symbol_report(parsed, cache_dir):
    recs = parsed["records"]
    install = parsed["install"] or {}
    slide = install.get("slide")
    out = []
    if slide is not None and recs:
        cache = Cache(Path(cache_dir))
        with cache_symbols(cache) as describe:
            def label(v):
                addr = (v & 0x0000FFFFFFFFFFFF) - slide
                if cache.locate(addr):
                    name = describe(addr)
                    return name.split(" ", 1)[-1].split("+0x")[0] if " " in name else name
                return "outside:" + hex(addr)
            for r in recs:
                syms = {}
                for k in ("lr", "f1", "f2", "f3", "f4"):
                    if k in r:
                        syms[k] = label(r[k])
                out.append(syms)
    return out


def report(text, cache_dir=DEFAULT_CACHE, symbolize=True):
    parsed = parse(text)
    recs = parsed["records"]
    syms = symbol_report(parsed, cache_dir) if symbolize else []
    install = parsed["install"]
    all_have = all(all(k in r and r[k] for k in ("src", "dst", "stride", "w", "h", "count")) for r in recs)
    srcs = sorted({(r["src"], r["stride"], r["w"], r["h"]) for r in recs})
    dsts = sorted({(r["dst"], r["count"]) for r in recs})
    by_fn = {k: Counter(s.get(k) for s in syms).most_common() for k in ("lr", "f1", "f2", "f3", "f4")}
    at = [r["at"] for r in recs]
    counts = [r["count"] for r in recs]
    return dict(
        installed=bool((install and install.get("hook") and install.get("protect_rc") == 0 and install.get("restore") == 0) or recs),
        install=install,
        armed=parsed["armed"],
        summary=parsed["summary"],
        n_records=len(recs),
        all_have_source_dest_geometry=all_have,
        unique_sources=len(srcs),
        unique_destinations=len(dsts),
        source_descriptors=[dict(src=hex(s), stride=st, w=w, h=h) for s, st, w, h in srcs[:16]],
        pixel_count_range=[min(counts), max(counts)] if counts else None,
        total_pixels=sum(counts),
        at_span_us=[min(at), max(at)] if at else None,
        stacks=by_fn,
        records=[dict(r, symbols=syms[i] if i < len(syms) else {}) for i, r in enumerate(recs)],
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--json")
    ap.add_argument("--cache", default=str(DEFAULT_CACHE))
    ap.add_argument("--symbolize", action="store_true")
    a = ap.parse_args()
    r = report(Path(a.log).read_text(encoding="utf-8", errors="replace"), a.cache, a.symbolize)
    if a.json:
        Path(a.json).write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in r.items() if k not in ("records", "stacks")}, ensure_ascii=False, indent=2))
    if a.symbolize:
        for k, v in r["stacks"].items():
            print(k, v[:8])
        for rec in r["records"][:3]:
            print("sample", {k: rec[k] for k in ("i", "seen", "at", "count", "w", "h", "stride", "src", "dst", "srcbits", "pre") if k in rec}, rec["symbols"])


if __name__ == "__main__":
    main()
