#!/usr/bin/env python3
"""Point libobjc's trampoline pool at our own table in the .15 subcache.

pool_create() normally copies the __TEXT segment of the image that contains
_objc_blockTrampolineImpl.  We replace the two loads that compute
``(source, size)`` with constants: source = our table in dyld_shared_cache_arm64e.15,
size = 0x8000 (table 0x4000 + implementation right behind it).
"""
import struct
import sys

SUB01 = (r'D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches'
         r'\com.apple.dyld\dyld_shared_cache_arm64e.01')
BAK01 = r'D:\ios\work\backup\dyld_shared_cache_arm64e.01.orig'

BASE = 0x180400000
TABLE = 0x1BFFC8000       # matches tools/mk_tramp_table.py

PATCHES = {
    0x180425030: 0xF01FDD13,   # adrp x19, #0x1bffc8000
    0x180425034: 0x91000273,   # add  x19, x19, #0
    0x180425038: 0xF01FDD54,   # adrp x20, #0x1bffd0000
    0x18042503c: 0x91000294,   # add  x20, x20, #0
    0x180425040: 0x14000015,   # b    #0x180425094
}
for va in range(0x180425044, 0x18042505C, 4):
    PATCHES[va] = 0xD503201F


def mappings(buf):
    mo, mc = struct.unpack_from('<II', buf, 0x10)
    out = []
    for i in range(mc):
        o = mo + i * 32
        addr, size, foff, prot = struct.unpack_from('<QQQ4xI4x', buf, o)
        out.append((addr, size, foff, prot))
    return out


def file_off(buf, va):
    for addr, size, foff, _ in mappings(buf):
        if addr <= va < addr + size:
            return foff + (va - addr)
    raise SystemExit('VA 0x%x not mapped' % va)


def main(argv):
    if '--restore' in argv:
        with open(BAK01, 'rb') as f:
            buf = bytearray(f.read())
        print('restored .01 from backup')
    else:
        with open(SUB01, 'rb') as f:
            buf = bytearray(f.read())
        for va, word in sorted(PATCHES.items()):
            off = file_off(buf, va)
            old = struct.unpack_from('<I', buf, off)[0]
            struct.pack_into('<I', buf, off, word)
            print('0x%x 0x%08X -> 0x%08X' % (va, old, word))
    with open(SUB01, 'wb') as f:
        f.write(buf)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
