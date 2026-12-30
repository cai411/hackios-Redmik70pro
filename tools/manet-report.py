"""Count evidence retained in a manet capture, not the replayed console lines."""
import argparse
from collections import Counter
from pathlib import Path
import re

CRASH = re.compile(
    r"hakios: crash (\S+)\[(\d+)\] signal (\d+) pc ([\da-f]+) lr [\da-f]+ sp [\da-f]+ "
    r"far ([\da-f]+) esr ([\da-f]+) slide ([\da-f]+)", re.I)
MEMORY = re.compile(
    r"\[\s*(\d+\.\d+)\]: memory: free (\d+), files (\d+), programs (\d+), wired (\d+) "
    r"\((\d+) surfaces (\d+), ramfs (\d+)\)")


def display_timing(text):
    connections = set(re.findall(
        r"manet-connect: pid=(\d+) step=(installed|scene-enter|display-link) "
        r"first=([01]) second=([01]) pending=([01]) at=(\d+)", text))
    meanings = {
        "installed": ("scene_hook", "display_link_hook"),
        "scene-enter": ("scene", "context"),
        "display-link": ("display", "backlight"),
    }
    for pid, step, first, second, pending, tick in sorted(connections, key=lambda row: int(row[-1])):
        a, b = meanings[step]
        yield f"Display PID {pid} tick {tick} {step} {a}={first} {b}={second} pending={pending}"
    probes = set(re.findall(
        r"manet-scene: pid=(\d+) step=(lookup|probe|begin|end) n=(\d+) ready=([01]) pending=([01]) at=(\d+)", text))
    queue = set(re.findall(
        r"manet-queue: seq=(\d+) set=([0-9a-f]+) clr=([0-9a-f]+) raw=([0-9a-f]+) "
        r"merged=([0-9a-f]+) found=([0-9a-f]+) at=(\d+)", text))
    for pid in sorted({p[0] for p in probes}, key=int):
        rows = sorted((p for p in probes if p[0] == pid), key=lambda p: int(p[-1]))
        yield (f"Display PID {pid} probes {sum(r[1]=='probe' for r in rows)}, "
               f"pending nil lookups {sum(r[1]=='lookup' and r[3:5]==('0','1') for r in rows)}, "
               f"native completions {sum(r[1]=='end' for r in rows)}")
        for _, step, n, ready, pending, tick in rows:
            if step != "probe" or ready == "1" or n in ("0", "50"):
                yield f"  tick {tick} {step} attempt={n} ready={ready} pending={pending}"
    if queue:
        counts = Counter()
        for _, set_bits, clear, raw, merged, found, _ in queue:
            s, c, r, m, f = (int(v, 16) for v in (set_bits, clear, raw, merged, found))
            counts["new"] += bool(s & ~c & r)
            counts["cleared"] += bool(c & r)
            counts["merged"] += bool(m)
            counts["resolved"] += bool(f)
            counts["missing"] += bool(m & ~f)
        yield f"Queue samples {len(queue)} {dict(counts)}"
        for row in sorted(queue, key=lambda r: int(r[0]))[:1]:
            yield f"  first retained seq={row[0]} tick={row[-1]}"


def report(text):
    yield from display_timing(text)
    events = set(CRASH.findall(text))
    bus = [e for e in events if e[2] == "10"]
    bus_pids = {e[1] for e in bus}
    exits = set(re.findall(r"\[(\d+)\]\) <\w+>: exited due to SIGBUS\b", text))
    yield (f"SIGBUS PIDs {len(bus_pids | exits)} (crash {len(bus_pids)}, launchd {len(exits)}), "
           f"crash names {len({e[0] for e in bus})}, "
           f"ESR classes {dict(sorted(Counter(int(e[5], 16) >> 26 for e in bus).items()))}")
    times = sorted(set(re.findall(r"(\d\d:\d\d:\d\d\.\d+) [^\n]+exited due to SIGBUS\b", text)))
    if times:
        yield f"Retained launchd SIGBUS interval {times[0]} .. {times[-1]}"
    signals_by_pid = {(int(e[1]), int(e[2])) for e in events}
    yield f"Crash records by signal (unique PIDs) {dict(sorted(Counter(s for _, s in signals_by_pid).items()))}"
    # Keep exit status, signals and process snapshots separate. Prefix lines are
    # replayed by the loader, while launchd may survive only in the tail.
    failed = set(re.findall(
        r"\((?:system|user/501)/([^ ]+) \[(\d+)\]\) <\w+>: exited due to exit\(1\), ran for (\d+)ms", text))
    if failed:
        counts = Counter(job for job, pid in {(job, pid) for job, pid, _ in failed})
        common = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:5]
        yield f"System and user/501 exit(1) PIDs {len({pid for _, pid, _ in failed})}, top jobs {common}"
    for name in ("SpringBoard", "backboardd"):
        signals = sorted({(int(e[1]), int(e[2])) for e in events if e[0] == name})
        yield f"{name} crash PID/signal {signals}"
        pattern = rf"com\.apple\.{name} \[(\d+)\]\) <\w+>: exited due to exit\((\d+)\)"
        exits = sorted({(int(pid), int(status)) for pid, status in re.findall(pattern, text)})
        if exits:
            yield f"{name} exit PID/status {exits}"
        entries = sorted({(int(pid), int(status)) for pid, status in re.findall(
            rf"errtrace: {name}\[(\d+)\] exit status=(-?\d+) on entry", text)})
        if entries:
            yield f"{name} SYS_exit entry PID/status {entries}"
        runtimes = sorted(int(ms) for job, _, ms in failed if job == f"com.apple.{name}")
        if runtimes:
            yield f"{name} exit(1) lifetimes in ms {runtimes}"
        samples = set(re.findall(rf"ustacks: {name}\[(\d+)\] \d+ threads?, [^\n]*?uptime ([\d.]+)", text))
        if samples:
            yield f"{name} samples (PID, uptime) {sorted(samples, key=lambda row: (float(row[1]), row[0]))}"
    totals = re.findall(r"ramfs: page allocation failed \((\d+) total\)", text)
    yield ("RAMFS highest logged failure count " + (str(max(map(int, totals))) if totals else "unobserved")
           + f", ENOSPC text present {'No space left on device' in text}")
    slab_totals = {}
    for stage, wait, code, n in re.findall(
            r"ramfs: slab failed stage=(\w+) wait=([01]) kr=(-?\d+) total=(\d+)", text):
        key = stage, wait
        slab_totals[key] = max(slab_totals.get(key, (0, "")), (int(n), code))
    for (stage, wait), (n, code) in sorted(slab_totals.items()):
        yield f"RAMFS slab stage={stage} wait={wait} highest logged total={n} kr at that count={code}"
    checks = sorted(set(re.findall(r"surf_test: (\d+) checks, (\d+) failed", text)))
    created = set(re.findall(r"MiniIOSurface: (\S+)\[\d+\] created surface (\d+):", text))
    yield (f"surf_test checks/failures {checks or 'unobserved'}, created by "
           f"{dict(sorted(Counter(owner for owner, sid in created).items()))}")
    layers = set(re.findall(r"MiniIOMobileFramebuffer: swap \d+ layer 0: surface (\d+) "
                            r"\((\d+x\d+) '([^']+)'\)", text))
    retries = set(re.findall(
        r"manet-upl: p=(\d+) total=(\d+) base=(\d+) len=(\d+) kr=(\d+) err=(\d+) at=(\d+)", text))
    if retries:
        ok = [r for r in retries if r[4:6] == ("0", "0")]
        yield (f"Retained UPL retries (first 128 logged) {len(ok)}/{len(retries)} successful, "
               f"map failures {sum(r[4] != '0' for r in retries)}, "
               f"other errors {sum(r[4] == '0' and r[5] != '0' for r in retries)}")
    frames = set(re.findall(
        r"manet-frame: shown=(\d+) layers=([0-9a-f]+) graphics=(\d+) base=(\d+) at=(\d+)", text))
    if frames:
        ordered = sorted(frames, key=lambda r: int(r[4]))
        yield (f"Early swaps retained {len(frames)}, first (shown, mask, graphics, base, tick) "
               f"{ordered[0]}, graphics with base {sum(r[2] == '1' and int(r[3]) > 0 for r in frames)}")
    swaps = set(re.findall(r"MiniIOMobileFramebuffer: the last swap: surfaces (\d+) "
                           r"\d+ \d+ \d+ \(found (\d+) [^\r\n]+", text))
    records = set(re.findall(r"MiniIOMobileFramebuffer: the last swap: surfaces [^\r\n]+", text))
    if records:
        valid = sum(bool(re.search(r"surfaces [1-9]\d* \d+ \d+ \d+ \(found 1 ", row))
                    for row in records)
        yield (f"Framebuffer layer 0 (ID, size, format) {sorted(layers)}; "
               f"distinct last-swap lines with layer 0 found {valid}/{len(records)}, "
               f"observed (ID, found) {sorted(swaps)}")
    # Identical pictures may persist for minutes. Count distinct observations
    # only when the kernel timestamp is present, so loader replay is harmless.
    probes = set(re.findall(
        r"\[\s*(\d+\.\d+)\]: manet-fb: (\d+x\d+) stride=(\d+) phys=(0x[\da-f]+) "
        r"dim=(\d+) match=(\d+)/256 lit=(\d+) changes=(\d+)", text))
    if probes:
        rows = sorted(probes, key=lambda r: float(r[0]))
        yield (f"Boot framebuffer {sorted({r[1:4] for r in rows})}, "
               f"uptime {rows[0][0]}..{rows[-1][0]}s, "
               f"exact grid matches {sum(r[5] == '256' for r in rows)}/{len(rows)}, "
               f"nonuniform grids {sum(int(r[7]) > 0 for r in rows)}/{len(rows)}")
    direct = set(re.findall(
        r"\[\s*(\d+\.\d+)\]: manet-fb: (\d+x\d+) stride=(\d+) phys=(0x[\da-f]+) "
        r"dim=(\d+) match=0/0 lit=(\d+) changes=(\d+)", text))
    if direct:
        yield (f"Direct framebuffer (no shadow comparison) {sorted({r[1:4] for r in direct})}, "
               f"nonuniform grids {sum(int(r[6]) > 0 for r in direct)}/{len(direct)}")
    skipped = set(re.findall(r"manet-fb: skipped graphics=\d+ flips=\d+ boot=\d+", text))
    if skipped:
        yield f"Skipped framebuffer reads {sorted(skipped)}"
    counts = re.findall(r"ramfs: single pages=(\d+) limit=(\d+)", text)
    if counts:
        yield f"Single-page pool highest logged pages/limit {max((int(n), int(m)) for n,m in counts)}"
    ready = set(re.findall(r"manet display pid=(\d+) attempts=(\d+) ready=([01])", text))
    if ready:
        yield f"Native display readiness (PID, attempts, ready) {sorted(ready)}"
    for marker in sorted(set(re.findall(r"hakios26: manet display (prepare begin|prepare complete|"
                                        r"pid=\d+ retry=\d+|0x[\da-f]+ stateControl=\w+)", text))):
        yield "Display trace " + marker
    loads = set(re.findall(r'proc (\d+): load code signature error (\d+) for file "([^"]+)"', text))
    for code, meaning in (("5", "LOAD_NOSPACE"), ("9", "LOAD_IOERROR")):
        affected = sorted({(int(pid), name) for pid, rc, name in loads if rc == code})
        if affected:
            yield f"{meaning} while loading signature: {affected}"
    for why in sorted(set(re.findall(r"== PANIC: (.+?) ==", text))):
        yield "Scheduled loader return" if why.startswith("return_panic:") else "Unexpected panic: " + why
    for row in sorted(set(MEMORY.findall(text)), key=lambda x: float(x[0])):
        yield ("uptime {}s | free {} files {} programs {} wired {} | {} surfaces "
               "{} MB | RAMFS {} MB").format(*row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+")
    args = parser.parse_args()
    print("Retained evidence only. Counts are per boot. A released test surface is not a desktop frame.")
    for name in args.logs:
        p = Path(name)
        print("\n" + p.name)
        for line in report(p.read_bytes().decode("utf-8", errors="replace")):
            print(line)
