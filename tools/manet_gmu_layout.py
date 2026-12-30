"""Audit local manet firmware against the Gen7 regions before any staging.

Input parser: local HackiOS-Ace5-lab/tools/ace5/inspect-adreno750-fw.py.
Output only contains metadata. No physical addresses are allocated.
"""
from pathlib import Path
import hashlib
import runpy
import sys


def layout(blocks):
    external = []
    tcm = {"ITCM": (0, 0x4000), "DTCM": (0x10004000, 0x10008000)}
    for block in blocks:
        if "reservation_bytes" not in block or block["region"] in tcm:
            continue
        address = int(block["address"], 0)
        size = block["reservation_bytes"]
        if address % 4096 or size <= 0:
            raise ValueError("Bad backing extent")
        external.append((address, address+size, block["region"]))
    # Two additional proposed windows from the reference, not firmware requests.
    windows = external + [(0x60002000, 0x60012000, "candidate-log"),
                          (0x60020000, 0x60032000, "candidate-HFI")]
    end = 0
    pages = 0
    alloc = 0
    for lo, hi, label in sorted(windows):
        if lo < end:
            raise ValueError("Overlapping 4K windows")
        end = (hi + 4095) & ~4095
        pages += (end-lo)//4096
        alloc += (end-lo+16383)//16384
        yield f"{label} [{lo:#010x},{hi:#010x}) rounded_end={end:#010x} pages4k={(end-lo)//4096}"
    yield f"candidate pages4k={pages} separate_16k_allocations_pages={alloc} excluding tables and TCM backup"
    for block in blocks:
        if not block["size"]:
            continue
        lo = int(block["address"], 0)
        hi = lo+block["size"]
        region = block["region"]
        if region in tcm:
            a, b = tcm[region]
            if not a <= lo < hi <= b:
                raise ValueError("TCM overflow")
        elif not any(a <= lo < hi <= b and label == region for a, b, label in external):
            raise ValueError("Payload outside firmware reservation")
        yield f"payload {region} [{lo:#010x},{hi:#010x}) bytes={hi-lo}"


if __name__ == "__main__":
    fw = Path(sys.argv[1])
    parser = runpy.run_path(sys.argv[2])["parse_gmu"]
    for name in ("gmu_gen70900.bin", "gen70900_sqe.fw", "gen70900_aqe.fw"):
        data = (fw/name).read_bytes()
        if not data:
            raise ValueError(name)
        print(name, len(data), hashlib.sha256(data).hexdigest())
    gmu = parser((fw/"gmu_gen70900.bin").read_bytes())
    print("blocks", len(gmu["blocks"]), "versions", gmu["versions"])
    print(*layout(gmu["blocks"]), sep="\n")
