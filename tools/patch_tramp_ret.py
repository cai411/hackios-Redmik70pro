"""Point libobjc's block-trampoline pool at an existing `ret` in libobjc.

The trampolines loader (0x180424ba8) does:

    handle  = dlopen("/usr/lib/libobjc-trampolines.dylib", 0x106);
    pool    = calloc(0x20, 1);
    pool[0] = dlsym(handle, "_objc_blockTrampolineImpl");
    pool[8] = dlsym(handle, "_objc_blockTrampolineStart");
    if (!pool[0]) -> "couldn't dlsym" -> abort

dlsym() returns NULL for every file-system image on this port (probe v6), so
every arm64e daemon dies.  This patch replaces the two dlsym calls with a
constant: both pool slots get STUB_VA, a `ret` that already exists inside
libobjc's own __TEXT (0x18041efd0, the epilogue of the routine that resolves a
class from an isa).  Nothing else in the cache is written, so no data that
libobjc references statically is disturbed.

usage: patch_tramp_ret.py [--restore]
"""

import os
import shutil
import struct
import sys

CACHE = (r'D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches'
         r'\com.apple.dyld\dyld_shared_cache_arm64e.01')
BACKUP = r'D:\ios\work\backup\dyld_shared_cache_arm64e.01.orig'

SEG_BASE = 0x180400000          # the single r-x mapping of .01 starts here
STUB_VA = 0x18041EFD0           # `ret` inside libobjc's code
SITE = 0x180424C08              # first instruction of the "dlsym Impl" sequence
SITE_END = 0x180424C2C          # resume at the pool[0] validity check
NOP = 0xD503201F


def adrp(rd, pc, target):
    d = ((target >> 12) - (pc >> 12)) & 0x1FFFFF
    immlo = d & 0x3
    immhi = (d >> 2) & 0x7FFFF
    return 0x90000000 | (immlo << 29) | (immhi << 5) | rd


def add_imm(rd, rn, imm12, shift=0):
    return 0x91000000 | (shift << 22) | (imm12 << 10) | (rn << 5) | rd


def str_imm(rt, rn, off):
    return 0xF9000000 | ((off // 8) << 10) | (rn << 5) | rt


def b(pc, target):
    return 0x14000000 | (((target - pc) >> 2) & 0x3FFFFFF)


def code():
    pc = SITE
    return [
        adrp(8, pc, STUB_VA & ~0xFFF),           # adrp x8, stub page
        add_imm(8, 8, STUB_VA & 0xFFF),          # add  x8, x8, #0xfd0
        str_imm(8, 20, 0),                       # str  x8, [x20]      pool[0]
        0xF900069F,                              # str  xzr, [x20, #8] pool[8] = 0
        NOP,
        b(SITE + 5 * 4, SITE_END),               # b    pool[0] check
        NOP,
        NOP,
        NOP,
    ]


def main(argv):
    if '--restore' in argv:
        shutil.copyfile(BACKUP, CACHE)
        print('restored %s' % CACHE)
        return 0
    if not os.path.exists(BACKUP):
        print('no backup at %s -- refusing' % BACKUP)
        return 1
    data = bytearray(open(CACHE, 'rb').read())
    off = SITE - SEG_BASE
    old = struct.unpack_from('<9I', data, off)
    words = code()
    for i, w in enumerate(words):
        struct.pack_into('<I', data, off + i * 4, w)
    open(CACHE, 'wb').write(data)
    print('site  %s' % ' '.join('%08x' % w for w in old))
    print('new   %s' % ' '.join('%08x' % w for w in words))
    print('pool[0]=pool[8]=0x%x' % STUB_VA)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
