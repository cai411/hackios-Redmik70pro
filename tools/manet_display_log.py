"""Compare SpringBoard startup, compositor and framebuffer evidence across RAM runs."""
import re
import sys
from pathlib import Path


def summarize(text):
    events = set()
    for match in re.finditer(r"(manet-(?:scene|connect|first|frame): [^\r\n]*?) at=(\d+)", text):
        events.add((int(match[2]), match[1]))
    for ticks, description in sorted(events):
        # Raw mach_absolute_time uses the device's 24 MHz timer, not time since oem run.
        yield f"counter_s={ticks / 24_000_000:.3f} {description}"
    crashes = set()
    for m in re.finditer(r"crash SpringBoard\[(\d+)\] signal (\d+) pc ([\da-f]+) [^\n]*?slide ([\da-f]+)", text):
        crashes.add((int(m[1]), int(m[2]), int(m[3], 16) - int(m[4], 16)))
    for pid, sig, pc in sorted(crashes):
        yield f"SpringBoard pid={pid} signal={sig} cache_pc={pc:#x}"
    for line in dict.fromkeys(re.findall(
            r"(?:manet-reserve:|manet-fb:|input: touch screen service |goodix: observed frames=|"
            r"MiniIOSurface: no memory for |--- loader_return_after expired ---)[^\r\n]*", text)):
        yield line


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        print(Path(arg).name)
        for line in summarize(Path(arg).read_text(encoding="utf8", errors="replace")):
            print(line)
