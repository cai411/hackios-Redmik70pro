#!/usr/bin/env python3
"""Install the A-case code cave into dyld_shared_cache_arm64e.15.

The cave copies x0..x5 and the caller's stack to /dev/console (falling back to
fd 2), then tail-calls the original _os_log_fault_impl through a patched `bl`
so the crash path continues unchanged.

  python tools/patch_cache_cave.py tools/cave_dump2.o            # install
  python tools/patch_cache_cave.py --restore                      # revert
"""
import struct
import sys
import os
import shutil

TREE = r"D:\ios\work\image-tree-prune-lcl-candidate"
CACHE = os.path.join(TREE, r"System\Library\Caches\com.apple.dyld\dyld_shared_cache_arm64e.15")
BACKUP = r"D:\ios\work\backup\dyld_shared_cache_arm64e.15.orig"
SEG_VA = 0x1B8400000
PATCH_VA = 0x1BC1563D0          # bl _os_log_fault_impl in the BaseBoardUI assert helper
STUB_VA = 0x1C0108E90
NOP = 0xD503201F
BL = 0x94000000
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


def bl_at(pc, target):
    delta = target - pc
    assert abs(delta) <= LIMIT, '%x out of bl range' % delta
    assert delta % 4 == 0
    return BL | ((delta >> 2) & 0x3FFFFFF)


def find_cave(d, need):
    best = None
    n = len(d)
    i = run = st = 0
    while i < n:
        if d[i] == 0:
            if run == 0:
                st = i
            run += 1
        else:
            if run >= need + 0x40:
                va = SEG_VA + st
                va_al = (va + 3) & ~3
                room = run - (va_al - va)
                if room >= need:
                    ok = all(abs(va_al - t) <= LIMIT and abs(va_al + need - t) <= LIMIT
                             for t in (PATCH_VA, STUB_VA))
                    if ok and (best is None or room > best[1]):
                        best = (va_al, room)
            run = 0
        i += 1
    return best


def restore():
    shutil.copyfile(BACKUP, CACHE)
    print('restored', CACHE)
    print('sha256', __import__('hashlib').sha256(open(CACHE, 'rb').read()).hexdigest().upper())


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
        raise SystemExit('no cave in range')
    cave_va, room = cave
    print('cave va 0x%x room 0x%x' % (cave_va, room))
    # patch the bl inside the cave
    enc = bl_at(cave_va + nop_off, STUB_VA)
    struct.pack_into('<I', code, nop_off, enc)
    print('cave bl at 0x%x -> 0x%x enc %08x' % (cave_va + nop_off, STUB_VA, enc))
    fo = cave_va - SEG_VA
    assert d[fo:fo + len(code)] == b'\0' * len(code)
    d[fo:fo + len(code)] = code
    pfo = PATCH_VA - SEG_VA
    old, = struct.unpack_from('<I', d, pfo)
    want = bl_at(PATCH_VA, cave_va)
    struct.pack_into('<I', d, pfo, want)
    print('site %08x -> %08x' % (old, want))
    open(CACHE, 'wb').write(bytes(d))
    print('written', len(d))


if __name__ == '__main__':
    if '--restore' in sys.argv:
        restore()
    else:
        install(sys.argv[1] if len(sys.argv) > 1 else 'tools/cave_dump2.o')
