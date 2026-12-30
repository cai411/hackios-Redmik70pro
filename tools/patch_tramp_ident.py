"""Replace libobjc's block-trampoline allocator with an identity return.

The allocator lives at 0x180424ba8 in dyld_shared_cache_arm64e.01 (inside
libobjc.A.dylib).  It dlopens /usr/lib/libobjc-trampolines.dylib, dlsyms
_objc_blockTrampolineImpl / _objc_blockTrampolineStart, builds a pool and
returns a fresh trampoline pointer.  This port's dyld cannot resolve symbols
for filesystem images, so the whole path is a dead end.

Instead of emulating the pool, we make the "trampoline" the block's own
original invoke pointer:

    ldr x0, [x0, #0x10]   ; Block_layout.invoke
    ret

so the caller stores the value it already had back into block->invoke.

Usage: patch_tramp_ident.py [--restore]
"""
import os
import shutil
import sys

SUB = r'D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld\dyld_shared_cache_arm64e.01'
BACKUP = r'D:\ios\work\backup\dyld_shared_cache_arm64e.01.orig'

BASE = 0x180400000
SITE = 0x180424BA8
ORIG = 0xd503237f          # pacibsp
NEW = [0xF9400800,         # ldr x0, [x0, #0x10]
       0xD65F03C0]         # ret


def main():
    restore = '--restore' in sys.argv
    if restore:
        shutil.copyfile(BACKUP, SUB)
        print('restored from backup')
        return
    data = bytearray(open(SUB, 'rb').read())
    off = SITE - BASE
    import struct
    cur = struct.unpack_from('<I', data, off)[0]
    if cur != ORIG:
        print('site word is %08x, expected %08x' % (cur, ORIG))
        if cur not in NEW:
            print('refusing to patch')
            return 1
    for i, w in enumerate(NEW):
        struct.pack_into('<I', data, off + 4 * i, w)
    open(SUB, 'wb').write(data)
    print('patched %#x -> ldr x0,[x0,#0x10]; ret' % SITE)
    return 0


if __name__ == '__main__':
    sys.exit(main())
