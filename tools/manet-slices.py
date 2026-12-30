"""Compare individual LE16 positions in Goodix sweeps. No cross-frame assembly."""
import argparse
import re
import statistics
import struct
from pathlib import Path


def read_slices(log):
    pattern = re.compile(r"goodix: slice (\d+) ms=(\d+) idx=(\d+) type=(\w+) off=(\d+) ([0-9a-f]+)")
    rows = {}
    for sweep, ms, idx, kind, off, data in pattern.findall(log):
        s, t, o = int(sweep), int(ms), int(off)
        if o not in range(16, 2276, 64) or len(data) != min(64, 2276-o)*2:
            continue
        key = s, o
        value = t, int(idx), int(kind, 0), bytes.fromhex(data)
        if rows.setdefault(key, value) != value:
            raise ValueError(f"conflicting replay {key}")
    return rows


def clusters(dips, width=40, base=178):
    """Candidate sensor indices for stationary holds only. No screen transform."""
    pending = {divmod((p-base)//2, width): 10000-v for p, v in dips.items()
               if base <= p < base+1440 and (p-base) % 2 == 0}
    groups = []
    while pending:
        stack = [next(iter(pending))]
        cells = {}
        while stack:
            r, c = stack.pop()
            if (r, c) in pending:
                cells[r, c] = pending.pop((r, c))
                stack.extend((r+i, c+j) for i in (-1, 0, 1) for j in (-1, 0, 1))
        if len(cells) >= 3 and len({r for r, c in cells}) >= 2:
            mass = sum(cells.values())
            centers = tuple(round(sum(p[k]*v for p, v in cells.items())/mass, 2)
                            for k in (0, 1))
            groups.append((len(cells), *centers))
    return sorted(groups, reverse=True)


def axis_peaks(words):
    """Check candidate 18+40 channel vectors against the mutual matrix."""
    result = []
    for offset, size in ((1634, 18), (1670, 40)):
        values = [words.get(offset+2*i, 0) for i in range(size)]
        if not all(8000 <= v <= 12000 for v in values):
            return None
        peak = max(range(size), key=values.__getitem__)
        if values[peak] < 10300:
            return None
        weights = {i: v-10000 for i, v in enumerate(values)
                   if abs(i-peak) <= 3 and v > 10100}
        if len(weights) < 2:
            return None
        result.append(round(sum(i*w for i, w in weights.items())/sum(weights.values()), 2))
    return tuple(result)


def compare(rows, start, end):
    positions = {}
    for s in sorted({k[0] for k in rows}):
        samples = [(o, *v) for (n, o), v in rows.items() if n == s]
        times = [v[1] for v in samples]
        # Exploratory band from the manet 9916R capture. Ignore small metadata
        # words and look for dips one candidate 40-word row apart.
        dips = {}
        words = {}
        for off, t, idx, kind, data in samples:
            group = 0 if t < start else 1 if t <= end else 2
            for i, (v,) in enumerate(struct.iter_unpack("<h", data)):
                positions.setdefault((kind, off+2*i), [[], [], []])[group].append(v)
                pos = off + 2*i
                if kind == 0x701:
                    words[pos] = v
                if kind == 0x701 and 208 <= pos < 1618 and 9000 <= v < 9700:
                    dips[pos] = v
        print(s, min(times), max(times), len(samples), "slices", sorted({v[3] for v in samples}),
              "dips", len(dips), "pairs80", sum(p+80 in dips for p in dips),
              "minimum (offset, value)", min(dips.items(), key=lambda x: x[1], default=None),
              "candidate (count,row,col)", clusters(dips), "axes", axis_peaks(words))
    ranked = []
    for key, groups in positions.items():
        if min(map(len, groups)) < 2:
            continue
        before, during, after = map(statistics.median, groups)
        quiet = groups[0] + groups[2]
        base = statistics.median(quiet)
        # Penalize offsets that drift before/after the gesture or vary while idle.
        noise = max(abs(before-after), statistics.median(abs(x-base) for x in quiet), 1)
        ranked.append((abs(during-base)/noise, key, groups))
    print(len(ranked), "comparable positions; largest relative shifts (exploratory)")
    for score, key, groups in sorted(ranked, reverse=True)[:10]:
        print(round(score, 2), key, groups)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("log", type=Path)
    p.add_argument("start_ms", type=int)
    p.add_argument("end_ms", type=int)
    a = p.parse_args()
    compare(read_slices(a.log.read_text(errors="replace")), a.start_ms, a.end_ms)
