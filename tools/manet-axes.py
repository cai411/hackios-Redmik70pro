"""Inspect time-stamped 9916R candidate channels. Missing samples are not lifts."""
import argparse
import re
import sys
from pathlib import Path
from statistics import median


def parse(text):
    samples = {}
    for match in re.finditer(r"goodix: axes (\d+) (\d+) (-?\d+) (-?\d+)\s", text):
        ms, index, x, y = map(int, match.groups())
        if not (-1 <= x <= 1700 and -1 <= y <= 3900):
            raise ValueError(f"bad coordinate at {ms}")
        if samples.setdefault(ms, (index, x, y)) != (index, x, y):
            raise ValueError(f"conflicting replay at {ms}")
    return [(t, *samples[t]) for t in sorted(samples)]


def read_peaks(text):
    peaks = {}
    for match in re.finditer(r"goodix: peak ((?:\d+ ){9}\d+)\s", text):
        t, axis, index, *values = map(int, match[1].split())
        if axis not in (0, 1) or index >= (18, 40)[axis] or max(values) != values[3]:
            raise ValueError(f"invalid peak at {t}")
        if peaks.setdefault((t, axis), (index, values)) != (index, values):
            raise ValueError(f"conflicting peak at {t}")
    return peaks


def centroid(peak, high=300, floor=100):
    index, values = peak
    cells = [(index+i-3, v-10000) for i, v in enumerate(values) if v > 10000+floor]
    if values[3] < 10000+high or len(cells) < 2:
        return -1
    mass = sum(w for _, w in cells)
    return (100*sum(i*w for i, w in cells)+mass//2)//mass


def verify_track(text, rows):
    expected = {t: (x, y) for t, index, x, y in rows}
    actual = {}
    for match in re.finditer(r"goodix: tracked (\d+) (-?\d+) (-?\d+)\s", text):
        t, x, y = map(int, match.groups())
        if actual.setdefault(t, (x, y)) != (x, y):
            raise ValueError(f"conflicting tracked replay at {t}")
    counts = set(map(int, re.findall(r"goodix: axes final valid=(\d+)", text)))
    if not actual or counts != {len(expected)} or actual != expected:
        raise ValueError(f"track mismatch or incomplete capture: {counts}, {len(actual)}, {len(expected)}")
    return len(actual)


def track(rows, peaks, high=150, floor=60):
    """Only relax an already active, spatially close axis with a strong partner."""
    previous = None
    hits = 0
    for t, index, x, y in rows:
        xy = [x, y]
        if previous and t-previous[0] > 500:
            previous = None
            hits = 0
        for axis, v in enumerate((x, y)):
            peak = peaks[t, axis]
            if centroid(peak) != v:
                raise ValueError(f"kernel centroid mismatch at {t} axis {axis}")
            if v < 0 and xy[1-axis] >= 0 and previous and hits >= 2:
                alt = centroid(peak, high, floor)
                if alt >= 0 and abs(alt-previous[1+axis]) <= 250:
                    xy[axis] = alt
        if min(xy) >= 0:
            hits += 1
            previous = t, *xy
        elif hits < 2 or max(xy) < 0:
            previous = None
            hits = 0
        yield t, index, *xy


def state(x, y):
    if x >= 0 and y >= 0:
        return "contact"
    return "quiet" if x == y == -1 else "partial"


def transitions(rows):
    """Offline only. Never synthesize a missing coordinate or bridge a long gap."""
    active = False
    hits = idle = 0
    last = None
    for ms, _, x, y in rows:
        if last is not None and ms-last > 500:
            if active:
                yield last, "lost"
            active = False
            hits = idle = 0
        last = ms
        hits = hits+1 if min(x, y) >= 0 else 0
        idle = idle+1 if x == y == -1 else 0
        if not active and hits >= 2:
            active = True
            yield ms, "down"
        elif active and idle >= 2:
            active = False
            yield ms, "up"


def summarize(rows, width):
    if not rows or width <= 0:
        raise ValueError("need samples and positive bin duration")
    gaps = [b[0]-a[0] for a, b in zip(rows, rows[1:])]
    print("samples", len(rows), "max gap ms", max(gaps, default=0),
          "gaps >500ms", sum(g > 500 for g in gaps))
    print("offline transitions", list(transitions(rows)))
    print("start_ms contact quiet x_only y_only median_x median_y (per available axis)")
    for start in range(0, rows[-1][0]+1, width):
        group = [(x, y) for ms, _, x, y in rows if start <= ms < start+width]
        hits = [(x, y) for x, y in group if state(x, y) == "contact"]
        quiet = group.count((-1, -1))
        axes = [[p[i] for p in group if p[i] >= 0] for i in (0, 1)]
        print(start, len(hits), quiet, *(len(a)-len(hits) for a in axes),
              *(round(median(a)/100, 2) if a else "-" for a in axes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("log", type=Path)
    parser.add_argument("--bin-ms", type=int, default=3000)
    parser.add_argument("--track", action="store_true")
    parser.add_argument("--verify-track", action="store_true")
    parser.add_argument("--replay-fixture", action="store_true")
    args = parser.parse_args()
    text = args.log.read_text(errors="replace")
    rows = parse(text)
    if args.track or args.replay_fixture or args.verify_track:
        peaks = read_peaks(text)
        rows = list(track(rows, peaks))
        if args.verify_track:
            print(verify_track(text, rows), "kernel samples matched", file=sys.stderr)
        if args.replay_fixture:
            for t, _, x, y in rows:
                i, a = peaks[t, 0]
                j, b = peaks[t, 1]
                print(t, i, *a, j, *b, x, y)
            raise SystemExit
    summarize(rows, args.bin_ms)
