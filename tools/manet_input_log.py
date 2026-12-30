"""Summarize retained input evidence without counting console replay twice."""
from pathlib import Path
import re
import sys
from statistics import median


def timings(text):
    for row in sorted(set(re.findall(
            r"input: register round=(\d+) type=(\d+) opened=(\d) scheduled=(\d+) attempt=(\d+) end=(\d+)", text)),
            key=lambda r: int(r[3])):
        n, kind, opened, start, attempt, end = map(int, row)
        yield (f"register round={n} type={kind} opened={opened} "
               f"wait_ms={(attempt-start)/24000:.2f} create_open_ms={(end-attempt)/24000:.2f}")
    rows = set(re.findall(
        r"input: timing n=(\d+) type=(\d+) virtual=(\d) event=(\d+) read=(\d+) begin=(\d+) end=(\d+)", text))
    moves = {}
    for row in sorted(rows, key=lambda r: int(r[3])):
        n, kind, route, event, read, begin, end = map(int, row)
        if not 0 < event <= read <= begin <= end:
            yield f"invalid timing n={n} event={event}"
            continue
        delays = [(read-event)/24000, (begin-read)/24000, (end-begin)/24000]
        yield (f"n={n} type={kind} virtual={route} event={event} "
               f"read_ms={delays[0]:.3f} prepare_ms={delays[1]:.3f} dispatch_ms={delays[2]:.3f}")
        if kind == 2:
            moves.setdefault(route, []).append(delays)
    for route, values in moves.items():
        for label, samples in zip(("read", "prepare", "dispatch"), zip(*values)):
            yield (f"moves virtual={route} logged={len(samples)} {label}_ms "
                   f"median={median(samples):.3f} max={max(samples):.3f}")


def summarize(text):
    yield from timings(text)
    rounds = set(map(int, re.findall(r"input: fresh client round=(\d+) type=\d+ service=null", text)))
    if rounds:
        yield f"service=null distinct_rounds={len(rounds)} last={max(rounds)}"
    for line in dict.fromkeys(re.findall(
            r"(?:input: (?:reader start|virtual unavailable|touch screen service)|"
            r"goodix: (?:drag ms=|input stop|observed frames=))"
            r"[^\r\n]*", text)):
        yield line
    # Untimed console replay can repeat identical down/up messages.
    deliveries = set(re.findall(
        r"\[\s*(\d+\.\d+)\]: hakios-touch: delivered pid=(\d+) type=(\d+)", text))
    for at, pid, t in sorted(deliveries, key=lambda row: float(row[0])):
        yield f"counter_s={at} hakios-touch: delivered pid={pid} type={t}"
    reads = {(t, event): int(at) for t, event, at in re.findall(
        r"input: read type=(\d+) event=(\d+) at=(\d+)", text)}
    posts = re.findall(
        r"input: (direct|virtual) post (?:n=\d+ )?type=(\d+) (rc=-?\d+|ok=\d+) event=(\d+)", text)
    seen = set()
    for route, t, result, event in dict.fromkeys(posts):
        seen.add((t, event))
        at = reads.get((t, event))
        delay = f"{(at - int(event)) / 24000:.2f}" if at is not None else "?"
        yield f"event={event} type={t} read_delay_ms={delay} {route} {result}"
    for t, event in reads:
        if (t, event) not in seen:
            yield f"event={event} type={t} read without retained post"


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        print(Path(arg).name)
        for line in summarize(Path(arg).read_text(encoding="utf8", errors="replace")):
            print(line)
