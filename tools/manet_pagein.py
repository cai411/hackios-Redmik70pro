"""Export APFS page-in failures, with a VM match only when unique, for one boot."""
import argparse
import csv
from pathlib import Path
import runpy
import struct

HERE = Path(__file__).resolve().parent
faults = runpy.run_path(str(HERE / "manet_faults.py"))


def lookup(volume, apfs, number):
    """Report a path only if it also resolves back to this inode."""
    inode = volume.inode(number)
    if inode is None:
        return "", ""
    header = inode.decmpfs
    compression = struct.unpack_from("<I", header, 4)[0] if header else 0
    seen, parts = set(), []
    while inode is not None and inode.obj_id != apfs.ROOT_DIR_INO_NUM:
        if inode.obj_id in seen or apfs.INO_EXT_TYPE_NAME not in inode.xf:
            return "", compression
        seen.add(inode.obj_id)
        parts.append(inode.xf[apfs.INO_EXT_TYPE_NAME].rstrip(b"\0").decode("utf-8", "replace"))
        inode = volume.inode(inode.parent_id)
    if inode is None:
        return "", compression
    path = "/" + "/".join(reversed(parts))
    try:
        if volume.lookup(path)[0] == number:
            return path, compression
    except (apfs.ApfsError, FileNotFoundError):
        pass
    return "", compression


def joined(text):
    vm = list(faults["events"](text, "vm"))
    crashes = {(int(pid), int(pc, 16), int(va, 16) & ((1 << 56)-1), int(esr, 16)): name
               for name, pid, sig, pc, va, esr, _ in faults["CRASH"].findall(text) if sig == "10"}
    for page in sorted(faults["events"](text, "in"), key=lambda p: p["at"]):
        matches = [f for f in vm if (f["p"], f["t"]) == (page["p"], page["t"])
                   and f["begin"] <= page["at"] <= f["at"]]
        f = matches[0] if len(matches) == 1 else None
        name = crashes.get((f["p"], f["pc"], f["va"], f["esr"])) if f else None
        offset = f["off"] if f and not f["map"] else None
        yield dict(pid=page["p"], tid=hex(page["t"]), sigbus_name=name, candidates=len(matches),
                   vm_begin=f and f["begin"], page_tick=page["at"], vm_end=f and f["at"],
                   pc=f and hex(f["pc"]), va=f and hex(f["va"]), esr=f and hex(f["esr"]),
                   vm_kr=f and f["kr"], object_offset=hex(offset) if offset is not None else None,
                   in_range=page["off"] <= offset < page["off"]+page["len"] if offset is not None else None,
                   inode=page["ino"], page_offset=hex(page["off"]), length=hex(page["len"]),
                   fail_offset=hex(page["fail"]), upl_kr=page["mapkr"], read_errno=page["err"],
                   site=page.get("site"), bytes=page.get("bytes"))


def file_offsets(records, data, directory):
    """VM object offsets need not include the pager's file displacement."""
    sb = runpy.run_path(str(HERE / "manet_sigbus.py"))
    crashes, _ = sb["parse"](data)
    cache = sb["Cache"](directory)
    for row in records:
        row.update(cache_path="", cache_offset="", file_in_range=None)
        if not row["sigbus_name"]:
            continue
        _, (_, pc, far, esr, slide) = crashes[row["pid"]]
        va = far & ((1 << 56) - 1)
        if (hex(pc), hex(va), hex(esr)) != (row["pc"], row["va"], row["esr"]):
            raise ValueError("Crash mismatch")
        loc = cache.locate(va - slide)
        if loc is None:
            continue
        suffix, offset = loc
        path = "/System/Library/Caches/com.apple.dyld/" + sb["CACHE"] + suffix
        row.update(cache_path=path, cache_offset=hex(offset))
        if path == row["path"]:
            start = int(row["page_offset"], 16)
            row["file_in_range"] = start <= offset < start + int(row["length"], 16)


def export(log, image, output, cache=None):
    records = list(joined(log.read_bytes().decode("utf-8", "replace")))
    if not records:
        raise ValueError("No complete manet-in records in this capture")
    builder = runpy.run_path(str(HERE / "container-image.py"))
    apfs = builder["apfs"]
    builder["image_files"](image, [])  # install the project's Windows pread shim
    archive = apfs.Container(str(image))
    try:
        volume = apfs.pick_volume(archive, None)
        paths = {i: lookup(volume, apfs, i) for i in {r["inode"] for r in records}}
        for row in records:
            row["path"], row["decmpfs"] = paths[row["inode"]]
    finally:
        archive.close()
    if cache:
        file_offsets(records, log.read_bytes(), cache)
        print("Same cache file and range:", sum(r["file_in_range"] is True for r in records))
    with output.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    print(len(records), "page-in errors,", sum(bool(r["path"]) for r in records), "paths verified,",
          sum(bool(r["sigbus_name"]) for r in records), "rows linked to SIGBUS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("image", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cache", type=Path, help="Matching split dyld cache directory")
    args = parser.parse_args()
    export(args.log, args.image, args.output, args.cache)
