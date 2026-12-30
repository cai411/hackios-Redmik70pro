#!/usr/bin/env python3
"""Patch the BaseBoardUI BSUIMappedImageCache fatal branch in dyld_shared_cache_arm64e.15.

0x1bc156240   tbz w24, #0, 0x1bc1562fc    ; w24 = createDirectoryAtPath:... result
0x1bc1562fc   ... assert "Couldn't create directory at %@ with error %@" then brk

-> nop: fall through to 0x1bc156244 and let the cache object exist without a
directory on disk.

  python tools/patch_cache_nes.py            # install
  python tools/patch_cache_nes.py --restore  # revert from backup
"""
import os
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dis_va as V

TREE = r"D:\ios\work\image-tree-prune-lcl-candidate"
CACHE = os.path.join(TREE, r"System\Library\Caches\com.apple.dyld\dyld_shared_cache_arm64e.15")
BACKUP = r"D:\ios\work\backup\dyld_shared_cache_arm64e.15.orig"
PATCH_VA = 0x1BC156240
NOP = 0xD503201F
ORIG = 0x360005F8   # tbz w24,#0,#0x1bc1562fc


def locate(va):
    a, seg, foff, i, p = V.find(va)
    return a, foff + (va - a), p


def main():
    if '--restore' in sys.argv:
        shutil.copyfile(BACKUP, CACHE)
        print('restored from backup')
        return
    a, off, path = locate(PATCH_VA)
    with open(path, 'r+b') as f:
        f.seek(off)
        cur = struct.unpack('<I', f.read(4))[0]
        print('before %08x  (segment base %x, file off %x)' % (cur, a, off))
        if cur != ORIG and cur != NOP:
            raise SystemExit('unexpected word %08x' % cur)
        f.seek(off)
        f.write(struct.pack('<I', NOP))
        f.seek(off)
        print('after  %08x' % struct.unpack('<I', f.read(4))[0])
    print('cache', path)


if __name__ == '__main__':
    main()
