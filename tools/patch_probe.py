"""Install the dlsym probe cave into libobjc's trampolines loader.

The cave object (tools/cave_probe.o) is built with `nop` where a call or jump
belongs; this tool fills in the real relative encodings for the fixed VA it is
copied to, writes it into dyld_shared_cache_arm64e.01, and redirects the
failure branch of the dlsym wrapper at 0x180424ffc to it.

usage: patch_probe.py [--restore]
"""

import os
import struct
import sys

CACHE = (r'D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches'
         r'\com.apple.dyld\dyld_shared_cache_arm64e.01')
BACKUP = r'D:\ios\work\backup\dyld_shared_cache_arm64e.01.orig'
OBJ = 'tools/cave_probe.o'
SEG_BASE = 0x180400000
CAVE_VA = 0x180442360
SITE_VA = 0x180424FFC
SITE_ORIG = 0xF90003F4              # str x20, [sp]
DLSYM = 0x18046058C
PRINT = 0x180432620
FATAL = 0x180425000
DLSYM = 0x18046058C
DLOPEN = 0x188138320
PRINT = 0x180432620
FATAL = 0x180425000
TARGETS = [
    (0xDEAD0001, DLOPEN, 'bl'),     # dlopen("/usr/lib/libRPAC.dylib", 6)
    (0xDEAD0002, DLSYM, 'bl'),      # dlsym(handle, "_malloc")
    (0xDEAD0003, PRINT, 'bl'),      # print record (does not return)
    (0xDEAD0004, FATAL, 'b'),       # original fatal path
]


def read_text(path):
    d = open(path, 'rb').read()
    magic, ct, cs, ft, nc, sc = struct.unpack_from('<IiiIII', d, 0)
    off = 32
    for _ in range(nc):
        cmd, sz = struct.unpack_from('<II', d, off)
        if cmd == 0x19:
            nsect = struct.unpack_from('<I', d, off + 64)[0]
            p = off + 72
            for _ in range(nsect):
                sn = d[p:p + 16].split(b'\0')[0].decode()
                addr, size, foff = struct.unpack_from('<QQI', d, p + 32)
                if sn == '__text' and size:
                    return d[foff:foff + size]
                p += 80
        off += sz
    raise SystemExit('no __text in %s' % path)


def encode(pc, target, kind):
    delta = target - pc
    if delta % 4:
        raise SystemExit('unaligned branch to 0x%x' % target)
    imm = delta >> 2
    base = 0x94000000 if kind == 'bl' else 0x14000000
    return base | (imm & 0x3FFFFFF)


def main(argv):
    if '--restore' in argv:
        d = open(BACKUP, 'rb').read()
        open(CACHE, 'wb').write(d)
        print('restored %s (%d bytes)' % (CACHE, len(d)))
        return 0

    text = bytearray(read_text(OBJ))
    for marker, target, kind in TARGETS:
        hits = [i for i in range(0, len(text) - 3, 4)
                if struct.unpack_from('<I', text, i)[0] == marker]
        if len(hits) != 1:
            raise SystemExit('marker 0x%08x found %d times' % (marker, len(hits)))
        off = hits[0]
        pc = CAVE_VA + off
        struct.pack_into('<I', text, off, encode(pc, target, kind))
        print('marker 0x%08x at cave+0x%x -> 0x%x (%s)' % (marker, off, target, kind))

    d = bytearray(open(BACKUP, 'rb').read())
    cave_off = CAVE_VA - SEG_BASE
    if any(d[cave_off:cave_off + len(text)]):
        raise SystemExit('cave window at 0x%x is not empty' % CAVE_VA)
    d[cave_off:cave_off + len(text)] = text
    site_off = SITE_VA - SEG_BASE
    cur = struct.unpack_from('<I', d, site_off)[0]
    print('site now 0x%08x (expected 0x%08x)' % (cur, SITE_ORIG))
    struct.pack_into('<I', d, site_off, encode(SITE_VA, CAVE_VA, 'bl'))
    open(CACHE, 'wb').write(d)
    print('cave %d bytes at 0x%x, site 0x%x -> 0x%x'
          % (len(text), CAVE_VA, SITE_VA, CAVE_VA))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
