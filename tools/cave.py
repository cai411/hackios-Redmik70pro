"""Find zero-filled code caves inside an executable Mach-O.

usage: cave.py FILE
"""

import struct
import sys

import stubnames

path = sys.argv[1]
data, segs, secs, fix = stubnames.load(path)
for seg in segs:
    print('seg %-14s vmaddr=0x%x size=0x%x' % (seg['name'], seg['vmaddr'], seg['vmsize']))


def off_of(va):
    for seg in segs:
        if seg['vmaddr'] <= va < seg['vmaddr'] + seg['filesize']:
            return seg['fileoff'] + (va - seg['vmaddr'])
    return None


best = []
for sname, sva, ssize in secs:
    if ssize < 64:
        continue
    off = off_of(sva)
    if off is None:
        continue
    blob = data[off:off + ssize]
    run = 0
    start = 0
    for i in range(0, len(blob) - 3, 4):
        w = struct.unpack_from('<I', blob, i)[0]
        if w == 0:
            if run == 0:
                start = i
            run += 1
        else:
            if run >= 8:
                best.append((run, sva + start, sname))
            run = 0
    if run >= 8:
        best.append((run, sva + start, sname))
best.sort(reverse=True)
for r, a, n in best[:10]:
    print('%4d words (0x%x bytes) at 0x%x in %s' % (r, r * 4, a, n))
