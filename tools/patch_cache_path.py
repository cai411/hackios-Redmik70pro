#!/usr/bin/env python3
"""Dump the path BSUIMappedImageCache tried to create, and skip the fatal branch.

Site 0x1bc156240 (tbz w24,#0,#0x1bc1562fc) becomes `b <cave>`; the cave writes
the path object it was handed to /dev/console and then branches to
0x1bc156244, the success continuation.

  python tools/patch_cache_path.py tools/cave_path.o
  python tools/patch_cache_path.py --restore
"""
import hashlib
import os
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dis_va as V

TREE = r"D:\ios\work\image-tree-prune-lcl-candidate"
CACHE = os.path.join(TREE, r"System\Library\Caches\com.apple.dyld\dyld_shared_cache_arm64e.15")
BACKUP = r"D:\ios\work\backup\dyld_shared_cache_arm64e.15.orig"

PATCH_VA = 0x1BC156240          # tbz w24,#0,#0x1bc1562fc
CONT_VA = 0x1BC156244           # continuation after the branch
ORIG = 0x360005F8
NOP = 0xD503201F
B = 0x14000000
LIMIT = 0x07FFFFFC


def macho_text(path):
    d = open(path, 'rb').read()
    magic, = struct.unpack_from('<I', d, 0)
    assert magic == 0xFEEDFACF, hex(magic)
    ncmds, = struct.unpack_from('<I', d, 16)
    off = 32
    for _ in range(ncmds):
        cmd, size = struct.unpack_from('<II', d, off)
        if cmd == 0x19:
            nsects, = struct.unpack_from('<I', d, off + 64)
            soff = off + 72
            for _s in range(nsects):
                sect = d[soff:soff + 16].rstrip(b'\0').decode()
                addr, sz = struct.unpack_from('<QQ', d, soff + 32)
                foff, = struct.unpack_from('<I', d, soff + 48)
                if sect == '__text':
                    return d[foff:foff + sz]
                soff += 80
        off += size
    raise SystemExit('no __text')


def b_at(pc, target):
    delta = target - pc
    assert abs(delta) <= LIMIT, '%x out of b range' % delta
    assert delta % 4 == 0
    return B | ((delta >> 2) & 0x3FFFFFF)


def seg_range():
    """File offset and size of the __TEXT segment that holds the patch site."""
    a, seg, fo, i, p = V.find(PATCH_VA)
    return p, a


def find_cave(d, need):
    """A window of zeros reachable from the patch site with a b/b<cond>."""
    seg_va = 0x1B8400000
    zero = b'\x00' * 0x100
    best = None
    pos = 0
    total = need + 0x40
    while True:
        i = d.find(zero, pos)
        if i < 0:
            break
        if i % 4:
            i += 4 - (i % 4)
        window = bytes(d[i:i + total])
        if len(window) == total and not window.strip(b'\x00'):
            va = seg_va + i
            if abs(va - CONT_VA) <= LIMIT:
                if best is None or abs(va - CONT_VA) < abs(best[0] + seg_va - CONT_VA):
                    best = (i, total)
        pos = i + 0x100
    return best


def restore():
    shutil.copyfile(BACKUP, CACHE)
    print('restored', CACHE)
    print('sha256', hashlib.sha256(open(CACHE, 'rb').read()).hexdigest().upper())


def install(obj):
    code = bytearray(macho_text(obj))
    print('cave code %d bytes' % len(code))
    nops = [i for i in range(0, len(code) - 3, 4)
            if struct.unpack_from('<I', code, i)[0] == NOP]
    assert len(nops) == 1, nops
    nop_off = nops[0]
    d = bytearray(open(CACHE, 'rb').read())
    cave = find_cave(d, len(code))
    if not cave:
        raise SystemExit('no cave')
    cave_fo, room = cave
    print('cave file off 0x%x room 0x%x' % (cave_fo, room))
    enc = b_at(0x1B8400000 + cave_fo + nop_off, CONT_VA)
    struct.pack_into('<I', code, nop_off, enc)
    print('cave branch at 0x%x -> 0x%x enc %08x' % (0x1B8400000 + cave_fo + nop_off, CONT_VA, enc))
    assert d[cave_fo:cave_fo + len(code)] == b'\0' * len(code)
    d[cave_fo:cave_fo + len(code)] = code
    pfo = 0
    # locate the file offset of the patch site
    a, seg, fo, i, p = V.find(PATCH_VA)
    pfo = fo + (PATCH_VA - a)
    old, = struct.unpack_from('<I', d, pfo)
    assert old == ORIG, hex(old)
    want = b_at(PATCH_VA, 0x1B8400000 + cave_fo)
    struct.pack_into('<I', d, pfo, want)
    print('site %08x -> %08x' % (old, want))
    open(CACHE, 'wb').write(bytes(d))
    print('written %d bytes, sha256 %s' % (
        len(d), hashlib.sha256(bytes(d)).hexdigest().upper()))


if __name__ == '__main__':
    if '--restore' in sys.argv:
        restore()
    else:
        install(sys.argv[1] if len(sys.argv) > 1 else r'tools\cave_path.o')
