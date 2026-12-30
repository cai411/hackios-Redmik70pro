"""Force libsystem_platform's unfair-lock entry points onto the classic
plain-CAS implementation, so no owner-token checks (and no BRK traps) run.

The port's kernel ulock bookkeeping hands libplatform owner "ids" that never
match what the newer tid-encoded lock paths expect, which turns every
contended/recursive lock into a "BUG IN CLIENT OF LIBPLATFORM" BRK.  The
plain fast path (word 0/1, casa + bounded wfe spin) needs nothing from the
kernel, so we redirect the public entry points at it.

usage: patch_platform_locks.py [--restore]
"""
import shutil
import struct
import sys

SUB = (r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library"
       r"\Caches\com.apple.dyld\dyld_shared_cache_arm64e.03")
BAK = r"D:\ios\work\backup\dyld_shared_cache_arm64e.03.orig"

SPIN = 0x18C821884      # classic lock slow path: cas + bounded wfe, no owner checks
TRY = 0x18C8233C4       # classic trylock: mov w8,#0 / casa / b.ne spin
UNLOCK = 0x18C8233E0    # classic unlock: stlr wzr,[x0]; ret

RET = 0xD65F03C0

PATCHES = [
    (0x18C81D390, SPIN, '_os_unfair_lock_lock'),
    (0x18C81D7E4, SPIN, '_os_unfair_lock_lock_with_options'),
    (0x18C81E5B8, SPIN, '_os_unfair_lock_lock_no_tsd'),
    (0x18C821B28, SPIN, '_os_unfair_lock_lock_with_flags'),
    (0x18C81DF7C, UNLOCK, '_os_unfair_lock_unlock'),
    (0x18C81E5D8, UNLOCK, '_os_unfair_lock_unlock_no_tsd'),
    (0x18C81EEDC, TRY, '_os_unfair_lock_trylock'),
    (0x18C81D7B8, RET, '_os_unfair_lock_assert_owner'),
    (0x18C81E8C0, RET, '_os_unfair_lock_assert_not_owner'),
]


def mappings(buf):
    mo, mc = struct.unpack_from('<II', buf, 0x10)
    out = []
    for i in range(mc):
        o = mo + i * 32
        addr, size, foff = struct.unpack_from('<QQQ', buf, o)
        out.append((addr, size, foff))
    return out


def va_to_off(maps, va):
    for addr, size, foff in maps:
        if addr <= va < addr + size:
            return foff + (va - addr)
    raise SystemExit('VA 0x%x not mapped' % va)


def branch(pc, target):
    delta = (target - pc) >> 2
    return 0x14000000 | (delta & 0x03FFFFFF)


def main():
    if '--restore' in sys.argv:
        shutil.copyfile(BAK, SUB)
        print('restored from backup')
        return
    shutil.copyfile(BAK, SUB)
    data = bytearray(open(SUB, 'rb').read())
    maps = mappings(bytes(data[:0x4000]))
    for va, target, name in PATCHES:
        off = va_to_off(maps, va)
        old = struct.unpack_from('<I', data, off)[0]
        new = RET if target == RET else branch(va, target)
        struct.pack_into('<I', data, off, new)
        print('%s 0x%x  %08x -> %08x  (%s)' % (name, va, old, new, hex(target)))
    open(SUB, 'wb').write(data)
    import hashlib
    print('sha256', hashlib.sha256(data).hexdigest())


main()
