"""Summarize single-finger Goodix logs, accounting for console replay and the 40-position cap."""
import re
import sys
from pathlib import Path
from statistics import median


def bottom(y):
    # Mirror goodix_report normalization and inject26's strict EDGE_BOTTOM comparison.
    return min(65535, y * 65535 // 3200) / 65535 > 1 - 34 / 874


def intervals(text):
    """Only timestamped positions within a contact, excluding identical console replays."""
    times = set()
    previous = None
    for line in text.splitlines():
        if "goodix: event up" in line:
            previous = None
        match = re.search(r"\[\s*(\d+\.\d+)\]: goodix: finger 0 at ", line)
        if match:
            now = float(match[1])
            if previous is not None and now > previous:
                times.add((previous, now))
            previous = now
    return [round(1000 * (b - a), 2) for a, b in sorted(times)]


def gestures(text):
    rows = {}
    active = None
    for line in text.splitlines():
        down = re.search(r"goodix: event down ms=(\d+) x=(\d+) y=(\d+)", line)
        if down:
            ms, x, y = map(int, down.groups())
            active = (ms, [(x, y)])
            continue
        if active is None:
            continue
        ms, points = active
        pos = re.search(r"goodix: finger 0 at (\d+), (\d+) \(of 1440 x 3200\)", line)
        if pos:
            points.append(tuple(map(int, pos.groups())))
        up = re.search(r"goodix: event up ms=(\d+) timeout=(\d+)", line)
        if up:
            end, timeout = map(int, up.groups())
            active = None
            if end >= ms and (ms not in rows or len(rows[ms][2]) < len(points)):
                rows[ms] = (end, timeout, points)
    return sorted(rows.items())


if __name__ == "__main__":
    for name in sys.argv[1:]:
        text = Path(name).read_text(errors="replace", encoding="utf-8")
        print(name)
        gaps = intervals(text)
        if gaps:
            print("logged position intervals", len(gaps), "median_ms", median(gaps), "max_ms", max(gaps))
        previous = None
        for ms, (end, timeout, points) in gestures(text):
            print(ms, "gap_ms", ms - previous if previous is not None else "-",
                  "duration_ms", end - ms, "timeout", timeout, "start", points[0],
                  "bottom", bottom(points[0][1]), "logged_moves", len(points) - 1,
                  "last_logged", points[-1])
            previous = end
        for summary in sorted(set(re.findall(r"goodix: (?:drag ms=|observed frames=|input stop )[^\r\n]+", text))):
            print(summary)
