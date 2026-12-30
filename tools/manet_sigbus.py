"""Report one boot's retained SIGBUS evidence using the iOS 27 split cache."""
import argparse
from bisect import bisect_right
from collections import Counter
from contextlib import ExitStack, contextmanager
import csv
from functools import lru_cache
from pathlib import Path
import re
import runpy
import struct

CRASH = runpy.run_path(str(Path(__file__).with_name("manet-report.py")))["CRASH"]
EXIT = re.compile(r"(?:(\d\d:\d\d:\d\d\.\d+) \((\S+) )?"
                  r"\[(\d+)\]\) <\w+>: (xpcproxy )?exited due to SIGBUS\b")
CACHE = "dyld_shared_cache_arm64e"
DEFAULT_DIR = Path("E:/ios-archive/work/image-tree-lcl-candidate-var47/dyldc")


def parse(data):
    # The loader replays selected lines. A record can follow another message
    # without a newline. Preserve physical LF line numbers for both sources.
    crashes, exits, proxy = {}, {}, {}
    for number, raw in enumerate(data.split(b"\n"), 1):
        line = raw.decode("utf-8", "replace")
        for match in CRASH.finditer(line):
            name, pid, sig, pc, far, esr, slide = match.groups()
            if sig == "10":
                record = (name, *[int(v, 16) for v in (pc, far, esr, slide)])
                if crashes.setdefault(int(pid), (number, record))[1] != record:
                    raise ValueError(f"Different SIGBUS records for PID {pid}, check boot boundaries")
        # Prefer the job notice. A supplementary proxy notice can survive alone.
        for match in EXIT.finditer(line):
            time, job, pid, is_proxy = match.groups()
            duration = re.search(r"ran for (\d+)ms", line[match.end():])
            record = (time or "", job or "", int(duration[1]) if duration else "")
            table = proxy if is_proxy else exits
            old = table.get(int(pid))
            if old and any(a != b and "" not in (a, b) for a, b in zip(old[1], record)):
                raise ValueError(f"Different exit records for PID {pid}, check boot boundaries")
            if old is None or record.count("") < old[1].count(""):
                table[int(pid)] = (number, record)
    for pid, entry in proxy.items():
        exits.setdefault(pid, entry)
    return crashes, exits


def decode(esr):
    # osfmk/arm64/proc_reg.h: EL0 instruction/data abort, WnR and FSC.
    ec, fsc = esr >> 26, esr & 63
    if ec not in (0x20, 0x24):
        return "unknown", ""
    access = "fetch" if ec == 0x20 else ("write" if esr & 64 else "read")
    return access, f"L{fsc - 4}" if 4 <= fsc <= 7 else ""


def mappings(directory):
    """Use the recorded subcache UUIDs and actual VM intervals, excluding holes."""
    main = (directory / CACHE).read_bytes()
    offset, count = struct.unpack_from("<II", main, 392)
    parts = [("", main[88:104])]
    for i in range(count):
        uuid, _, suffix = struct.unpack_from("<16sQ32s", main, offset + 56*i)
        parts.append((suffix.rstrip(b"\0").decode("ascii"), uuid))
    regions = []
    for suffix, uuid in parts:
        path = directory / (CACHE + suffix)
        with path.open("rb") as f:
            header = f.read(0x4000)
        if not header.startswith(b"dyld_v1  arm64e") or header[88:104] != uuid:
            raise ValueError(f"Wrong cache part {path}")
        offset, count = struct.unpack_from("<II", header, 16)
        for i in range(count):
            start, size, fileoff = struct.unpack_from("<QQQ", header, offset + i*32)
            if fileoff + size > path.stat().st_size:
                raise ValueError(f"Truncated {path}")
            regions.append((start, start + size, fileoff, suffix))
    return main, sorted(regions)


class Cache:
    def __init__(self, directory):
        main, self.regions = mappings(directory)
        self.directory = directory
        self.symbol_uuid = main[400:416]
        self.starts = [r[0] for r in self.regions]
        self.segments = []
        # Main image table includes /usr/lib/dyld, which lacks LC_ID_DYLIB.
        offset, count = struct.unpack_from("<II", main, 448)
        with ExitStack() as stack:
            files = {}
            for i in range(count):
                base, pathoff = struct.unpack_from("<Q16xI", main, offset + i*32)
                name = main[pathoff:main.index(0, pathoff)].decode().split("/")[-1]
                suffix, pos = self.locate(base)
                if suffix not in files:
                    files[suffix] = stack.enter_context((directory / (CACHE + suffix)).open("rb"))
                f = files[suffix]
                f.seek(pos)
                magic, ncmds, size = struct.unpack_from("<I12xII", f.read(32))
                if magic != 0xfeedfacf:
                    raise ValueError(f"Bad Mach-O header for {name}")
                cmds = f.read(size)
                p = 0
                for _ in range(ncmds):
                    cmd, length = struct.unpack_from("<II", cmds, p)
                    if cmd == 0x19:
                        seg, start, length_vm = struct.unpack_from("<16sQQ", cmds, p+8)
                        seg = seg.rstrip(b"\0").decode()
                        # __LINKEDIT is shared by many images.
                        if length_vm and seg != "__LINKEDIT":
                            self.segments.append((start, start + length_vm, name, seg, base))
                    p += length
        self.segments.sort()
        self.bases = [s[0] for s in self.segments]

    def locate(self, addr):
        i = bisect_right(self.starts, addr) - 1
        if i >= 0:
            start, end, offset, suffix = self.regions[i]
            if addr < end:
                return suffix, offset + addr - start
        return None

    def resolve(self, addr):
        location = self.locate(addr)
        if location is None:
            return "outside", "", ""
        suffix, pos = location
        image = ""
        i = bisect_right(self.bases, addr) - 1
        if i >= 0:
            start, end, name, seg, base = self.segments[i]
            if addr < end:
                image = f"{name}+{addr-base:#x}" if seg == "__TEXT" else f"{name}:{seg}+{addr-start:#x}"
        return suffix or "main", hex(pos), image


@contextmanager
def cache_symbols(cache):
    """Only use a local symbol when its address equals an LC_FUNCTION_STARTS entry."""
    def read(addr, length):
        part, offset = cache.locate(addr)
        with (cache.directory / (CACHE + part)).open("rb") as f:
            f.seek(offset)
            return f.read(length)

    @lru_cache(None)
    def functions(base):
        size, = struct.unpack_from("<I", read(base, 32), 20)
        cmds = read(base+32, size)
        p = 0
        link = info = None
        while p < size:
            cmd, length = struct.unpack_from("<II", cmds, p)
            if length < 8 or p + length > size:
                raise ValueError(f"Bad load command at {base:#x}")
            if cmd == 0x19 and cmds[p+8:p+24].rstrip(b"\0") == b"__LINKEDIT":
                vm, _, off = struct.unpack_from("<QQQ", cmds, p+24)
                link = vm - off
            if cmd == 0x26:
                info = struct.unpack_from("<II", cmds, p+8)
            p += length
        if link is None or not info or base not in entries:
            return [], {}
        starts = []
        address, delta, shift = base, 0, 0
        for byte in read(link+info[0], info[1]):
            delta |= (byte & 127) << shift
            if byte & 128:
                shift += 7
                continue
            if not delta:
                break
            address += delta
            starts.append(address)
            delta = shift = 0
        first, count = entries[base]
        symbols.seek(0x4000 + nlist + 16*first)
        names = {value: index for index, _, section, _, value
                 in struct.iter_unpack("<IBBHQ", symbols.read(16*count)) if section == 1}
        return starts, names

    def describe(addr):
        label = cache.resolve(addr)[2]
        if not label or ":" in label:
            return hex(addr)
        base = cache.segments[bisect_right(cache.bases, addr)-1][4]
        starts, names = functions(base)
        i = bisect_right(starts, addr)-1
        if i < 0 or starts[i] not in names:
            return label
        symbols.seek(0x4000 + strings + names[starts[i]])
        name = symbols.read(512).split(b"\0")[0].decode("utf-8", "replace")
        return f"{label} {name}+{addr-starts[i]:#x}"

    with (cache.directory / (CACHE + ".symbols")).open("rb") as symbols:
        if symbols.read(0x4000)[88:104] != cache.symbol_uuid:
            raise ValueError("Cache and .symbols UUIDs differ")
        nlist, _, strings, _, offset, count = struct.unpack("<6I", symbols.read(24))
        symbols.seek(0x4000 + offset)
        entries = {cache.starts[0]+diff: (first, n) for diff, first, n
                   in struct.iter_unpack("<QII", symbols.read(count*16))}
        yield describe


def show_stacks(cache, data, crashes, samples=False):
    lines = data.split(b"\n")
    with cache_symbols(cache) as describe:
        for pid, (line, (name, pc, _, _, slide)) in sorted(crashes.items()):
            if name != "SpringBoard":
                continue
            print(f"\n{pid} PC {describe(pc-slide)}")
            if not lines[line].startswith(b"hakios:   x0 "):
                continue
            for i, raw in enumerate(lines[line+1:line+25]):
                m = re.fullmatch(rb"hakios:   frame (\d+): ([0-9a-f]+)\r?", raw)
                if not m or int(m[1]) != i:
                    break
                call = int(m[2], 16) - 4
                print(f"  {i:2} {describe(call-slide) if cache.locate(call-slide) else hex(call)}")
        if samples:
            for i, raw in enumerate(lines[:-1]):
                m = re.search(rb"ustacks: SpringBoard\[(\d+)\].*?slide (0x[0-9a-f]+), uptime ([\d.]+)", raw)
                if not m or b"ustacks:  thread " not in lines[i+1]:
                    continue
                print(f"\nPID {int(m[1])} uptime {m[3].decode()} first sampled thread")
                for j, word in enumerate(re.findall(rb"0x[0-9a-f]+", lines[i+1].split(b":  thread ")[-1].split(b": ", 1)[-1])):
                    addr = int(word, 16)
                    if addr:
                        print(f"  {j:2} {describe(addr-int(m[2], 16)-(4 if j else 0))}")


def rows(crashes, exits, cache):
    for pid in sorted(crashes.keys() | exits.keys()):
        row = dict(pid=pid, name="", crash_line="", exit_line="", time="", job="", ms="",
                   esr="", access="", translation="", slide="", pc="", far="")
        if pid in exits:
            row["exit_line"], (row["time"], row["job"], row["ms"]) = exits[pid]
        if pid in crashes:
            line, (name, pc, far, esr, slide) = crashes[pid]
            row.update(name=name, crash_line=line, pc=hex(pc), far=hex(far),
                       esr=hex(esr), slide=hex(slide))
            row["access"], row["translation"] = decode(esr)
        for field in ("pc", "far"):
            part, offset, image = ("", "", "")
            if pid in crashes:
                part, offset, image = cache.resolve(int(row[field], 16) - int(row["slide"], 16))
            row.update({field+"_part": part, field+"_file_offset": offset, field+"_image": image})
        yield row


def lifetime(ms):
    if ms == "":
        return "unknown"
    return ("<1s", "1-<10s", "10-<60s", ">=60s")[bisect_right((1000, 10000, 60000), ms)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--cache", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--csv", type=Path, help="Create a new UTF-8 CSV")
    parser.add_argument("--stacks", action="store_true", help="Resolve SpringBoard frames with .symbols")
    parser.add_argument("--springboard", action="store_true", help="All SpringBoard signals and samples only")
    args = parser.parse_args()
    data = args.log.read_bytes()
    if args.springboard:
        cache = Cache(args.cache)
        seen = set()
        for i, raw in enumerate(data.split(b"\n"), 1):
            for match in CRASH.finditer(raw.decode("utf-8", "replace")):
                name, pid, sig, pc, far, esr, slide = match.groups()
                if name == "SpringBoard" and match.groups() not in seen:
                    seen.add(match.groups())
                    print(f"line {i} signal {sig}")
                    show_stacks(cache, data, {int(pid): (i, (name, int(pc, 16), 0, 0, int(slide, 16)))})
        show_stacks(cache, data, {}, samples=True)
        return
    crashes, exits = parse(data)
    print(f"PID union {len(crashes.keys() | exits.keys())}, crash {len(crashes)}, "
          f"launchd {len(exits)}, both {len(crashes.keys() & exits.keys())}")
    if not crashes and not exits:
        return
    cache = Cache(args.cache) if crashes else None
    records = list(rows(crashes, exits, cache))
    if args.csv:
        with args.csv.open("x", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=records[0].keys())
            writer.writeheader()
            writer.writerows(records)
    for field in ("esr", "slide", "pc_part", "far_part"):
        print(field, dict(Counter(r[field] or "unknown" for r in records)))
    for field in ("pc", "far"):
        counts = Counter(r[field] for r in records if r[field])
        print(field, len(counts), "distinct, repeated", {v:n for v,n in counts.items() if n > 1})
    print("lifetime", dict(Counter(lifetime(r["ms"]) for r in records)))
    print("access / FAR", dict(Counter((r["access"], "outside" if r["far_part"] == "outside" else "cache")
                                       for r in records if r["far"])))
    print("SpringBoard: PID, lifetime(ms), ESR, access, PC, image, FAR, part, image, lines")
    for r in records:
        if r["name"] == "SpringBoard" or r["job"].endswith("/com.apple.SpringBoard"):
            print(*(r[k] or "-" for k in ("pid", "ms", "esr", "access", "pc", "pc_image",
                                           "far", "far_part", "far_image", "crash_line", "exit_line")))
    if args.stacks and crashes:
        show_stacks(cache, data, crashes)


if __name__ == "__main__":
    main()
