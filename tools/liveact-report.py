"""Extract daemon samples, SpringBoard waits and memory reports from a var49 capture.

Uses only the local var47 image index. Addresses outside a known __TEXT range
stay numeric. Replays are keyed by the recorded timestamp, never by PID alone.
"""
import argparse
from bisect import bisect_right
from pathlib import Path
import pickle
import re

ROOT = Path(__file__).resolve().parents[1]
HEADER = re.compile(r"ustacks: (\S+)\[(\d+)\] (\d+) threads, shared cache slide "
                    r"(0x\w+), uptime ([\d.]+), at (\d+)")
THREAD = re.compile(r'ustacks:\s+thread (0x[0-9a-f]+)(.*?): ((?:0x[0-9a-f]+ ?)+)')
END_HEADER = re.compile(r"hakios: stacks of (\S+) \(slide ([0-9a-f]+)\)")
END_THREAD = re.compile(r"hakios:   thread (\w+) pc (\w+) lr (\w+):([ 0-9a-f]*)")
EXIT_ENTRY = re.compile(r"errtrace: (\S+)\[(\d+)\] exit status=(-?\d+) on entry")
EXIT_FRAMES = re.compile(r"errtrace:\s+slide ([0-9a-f]+) lr ([0-9a-f]+):([ 0-9a-f]*)")
EVENT = re.compile(r"liveactivit|sessionservices|alertclient|alertserver|"
                   r"memory: .* surfaces |== PANIC:|loader_return_after expired|"
                   r"ActivityKit bypass: .*skipped|late diag: sample stage|"
                   r"crash (?:appprotectiond|SpringBoard)\[|ContainerFetchError|"
                   r"APContainer\.swift|Couldn't get main container|appprotectiond.*exited due|"
                   r"objc-load-test|dlopen_test|dlopen failed|^\s*OPENED|libobjc-trampolines|"
                   r"cs_invalid_page.*\[appprotectiond\]|appprotectiond.*(?:query result|crashed \d+ times|NOT_CODESIGNED)", re.I)
CRASH = re.compile(r"hakios: crash (\S+)\[(\d+)\] signal (\d+) pc (\w+) .*?slide (\w+)")


class IndexReader(pickle.Unpickler):
    def find_class(self, module, name):
        raise ValueError("Unexpected object in image index")


class Images:
    def __init__(self):
        with (ROOT / "tmp/cachemap_var47.pkl").open("rb") as index:
            self.rows = IndexReader(index).load()
        self.bases = [row[0] for row in self.rows]

    def resolve(self, raw, slide):
        addr = int(raw, 16) - slide
        index = bisect_right(self.bases, addr) - 1
        if index >= 0:
            base, size, name, _, _ = self.rows[index]
            if addr < base + size:
                return f"{name.rsplit('/', 1)[-1]}+{addr - base:#x}"
        return hex(int(raw, 16))


def report(path, process):
    images = Images()
    seen = set()
    active = None
    slide = 0
    count = 0
    crashes = set()
    invalid = set()
    rejected = set()
    grants = set()
    pending_exit = None
    exit_traces = set()
    replay = False
    # Split only on LF so that binary markers don't shift the raw log line numbers.
    for number, raw in enumerate(path.read_bytes().split(b"\n"), 1):
        line = raw.rstrip(b"\r").decode("utf-8", "replace")
        def emit(message):
            print(f"{number:6}  {message}")

        # Only attribute the immediately following frame line. It has no PID
        # of its own and the loader can interleave messages or truncate them.
        if pending_exit and (frames := EXIT_FRAMES.search(line)):
            key = pending_exit, frames.groups()
            if key not in exit_traces:
                exit_traces.add(key)
                offset, lr, chain = frames.groups()
                stack = " <- ".join(images.resolve(pc, int(offset, 16))
                                    for pc in [lr, *chain.split()])
                emit(f"exit entry {pending_exit[0]}[{pending_exit[1]}] status={pending_exit[2]} {stack}")
        pending_exit = None
        if (entry := EXIT_ENTRY.search(line)) and entry[1] == process:
            pending_exit = entry.groups()
        if "--- kept lines " in line:
            replay = True
        if "--- end of kept lines" in line:
            replay = False
        if match := CRASH.search(line):
            crashes.add(match.groups())
        if match := re.search(r"cs_invalid_page.*p=(\d+)\[appprotectiond\]", line):
            invalid.add(match[1])
        if match := re.search(r"appprotectiond\[(\d+):\d+\].*NOT_CODESIGNED", line):
            rejected.add(match[1])
        if match := re.search(r"Issuing token to pid (\d+) for identifier = "
                              r"\[com\.apple\.appprotectiond\]\(container_class_t\(rawValue: (\d+)\)", line):
            if match.groups() not in grants:
                grants.add(match.groups())
                emit(f"appprotectiond PID {match[1]} granted container class {match[2]}")
            continue
        if match := HEADER.search(line):
            name, pid, _, offset, _, tick = match.groups()
            active = None
            if name == process:
                slide = int(offset, 16)
                active = (name, pid, tick)
                if active not in seen:
                    count += 1
                    emit(match[0])
                    seen.add(active)
            continue
        if match := END_HEADER.search(line):
            active = None
            if match[1] == process:
                slide = int(match[2], 16)
                active = ("end", number)
                emit(match[0])
            continue
        if active and (match := THREAD.search(line)) and active[0] != "end":
            key = (active, match[1])
            if key not in seen:
                seen.add(key)
                # loader_keep_replay uses a 200-byte buffer and skips one byte
                # at a wrap. A final partial address cannot be reconstructed.
                pcs = match[3].split()
                truncated = replay and len(raw.rstrip(b"\r")) == 198
                if truncated and not line.endswith(" "):
                    pcs.pop()
                frames = [images.resolve(pc, slide) for pc in pcs]
                if truncated:
                    frames.append("[replay truncated]")
                emit(f"  {match[1]}{match[2]}  " + " <- ".join(frames))
            continue
        if active and active[0] == "end" and (match := END_THREAD.search(line)):
            pcs = [match[2], match[3], *match[4].split()]
            emit(f"  0x{match[1]}  " + " <- ".join(images.resolve(pc, slide) for pc in pcs))
            continue
        if EVENT.search(line) and line not in seen and "keep_words=" not in line:
            emit(line)
            seen.add(line)
        if "sample SpringBoard t0 fr ActivityKit+" in line and (
            "+0x75b4c " in line or "+0x14b74 " in line
        ):
            emit(line)
    print(f"{count} distinct periodic samples of {process}")
    print("Distinct crash records by process, PID, signal, PC and slide (retained log only)")
    for name in ("liveactivitiesd", "appprotectiond", "SpringBoard"):
        selected = [c for c in crashes if c[0] == name]
        sites = sorted({(sig, images.resolve(pc, int(slide, 16)))
                        for _, _, sig, pc, slide in selected})
        print(f"{name}: {len(selected)} records, {sites}")
    print("Signal 10 across all processes:", sum(c[2] == "10" for c in crashes))
    print("appprotectiond unique PIDs with cs_invalid_page:", len(invalid))
    print("appprotectiond unique PIDs with NOT_CODESIGNED:", len(rejected))
    print("PIDs with both symptoms:", sorted(map(int, invalid & rejected)))
    print("Container classes granted to appprotectiond:", sorted({int(k) for _, k in grants}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--process", default="liveactivitiesd")
    args = parser.parse_args()
    report(args.log, args.process)
