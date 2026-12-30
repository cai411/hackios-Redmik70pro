import re, sys

path = r"dump\manet.dts"
lines = open(path, encoding="utf-8", errors="ignore").read().splitlines()

# locate reserved-memory block by brace depth
start = None
for i, l in enumerate(lines):
    if re.match(r"\s*reserved-memory\s*\{", l):
        start = i
        break
print("reserved-memory at line", start + 1 if start is not None else None)

depth = 0
regions = []
node = None
for i in range(start, len(lines)):
    l = lines[i]
    depth += l.count("{") - l.count("}")
    m = re.match(r"\s*([A-Za-z0-9_,\-@]+)\s*\{", l)
    if m and depth >= 1:
        node = m.group(1)
    r = re.search(r"reg\s*=\s*<0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)>", l)
    if r and node:
        hi, lo, hsz, lsz = (int(x, 16) for x in r.groups())
        addr = (hi << 32) | lo
        size = (hsz << 32) | lsz
        if size:
            regions.append((addr, size, node))
    if depth == 0 and i > start:
        break

regions.sort()
HIGH = 0x80000000
regions = [r for r in regions if r[0] >= HIGH or r[0] + r[1] > HIGH]
print(f"{len(regions)} fixed regions above 0x80000000\n")
end_prev = None
for addr, size, name in regions:
    gap = ""
    if end_prev is not None and addr > end_prev:
        gap = f"   <-- GAP {(addr-end_prev)/1024/1024:.1f} MB"
    print(f"{addr:#012x} - {addr+size:#012x}  {size/1024/1024:7.2f} MB  {name}{gap}")
    end_prev = max(end_prev or 0, addr + size)
