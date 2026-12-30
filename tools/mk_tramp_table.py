#!/usr/bin/env python3
"""Build a real objc block-trampoline table inside a dyld cache subcache.

The pool machinery in libobjc copies the ``__TEXT`` segment of the image that
contains ``_objc_blockTrampolineImpl`` into a freshly allocated block, then
hands out ``block + 0x4000 + index*8`` as the callable trampoline address and
parks the block descriptor at ``block + index*8``.

We therefore place, in a free zero window of ``dyld_shared_cache_arm64e.15``:

  +0x0000 .. +0x3fff   0x800 stubs, 8 bytes each:  ``adr x9, .`` ; ``b impl``
  +0x4000 ..           the common implementation, which shifts the argument
                       registers right by one and tail-calls ``block->invoke``

usage: mk_tramp_table.py [--scan] [--apply] [--restore]
"""
import struct
import sys

SUB15 = (r'D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches'
         r'\com.apple.dyld\dyld_shared_cache_arm64e.15')
BAK = r'D:\ios\work\backup\dyld_shared_cache_arm64e.15.orig'

BASE = 0x1B8400000          # first mapping of the .15 subcache
TABLE_SIZE = 0x4000         # 0x800 entries * 8 bytes
SPAN = 0x8000               # table + impl copy source
NSLOTS = 0x800


def rd(path):
    with open(path, 'rb') as f:
        return bytearray(f.read())


def mappings(buf):
    mo, mc = struct.unpack_from('<II', buf, 0x10)
    out = []
    for i in range(mc):
        o = mo + i * 32
        addr, size, foff, prot = struct.unpack_from('<QQQ4xI4x', buf, o)
        out.append((addr, size, foff, prot))
    return out


def scan(buf, need):
    """Return a 0x4000 aligned VA inside an executable mapping with `need`
    zero bytes."""
    for addr, size, foff, prot in mappings(buf):
        if not (prot & 4):
            continue
        start = (addr + 0x3FFF) & ~0x3FFF
        end = addr + size
        va = start
        while va + need <= end:
            off = foff + (va - addr)
            if buf[off:off + need] == b'\0' * need:
                return va
            va += 0x4000
    return None


def adr(rd_reg, imm):
    immlo = imm & 3
    immhi = (imm >> 2) & 0x7FFFF
    return 0x10000000 | (immlo << 29) | (immhi << 5) | rd_reg


def b(from_va, to_va):
    d = to_va - from_va
    assert d % 4 == 0
    imm = (d >> 2) & 0x3FFFFFF
    return 0x14000000 | imm


def impl_words():
    # x9 = trampoline address on entry
    return [
        0xD1401129,   # sub  x9, x9, #0x4000      -> slot address
        0xF940012B,   # ldr  x11, [x9]            -> block descriptor
        0xF9400D6C,   # ldr  x12, [x11, #0x18]    -> invoke
        0xAA0703E8,   # mov  x8, x7
        0xAA0603E7,   # mov  x7, x6
        0xAA0503E6,   # mov  x6, x5
        0xAA0403E5,   # mov  x5, x4
        0xAA0303E4,   # mov  x4, x3
        0xAA0203E3,   # mov  x3, x2
        0xAA0103E2,   # mov  x2, x1
        0xAA0003E1,   # mov  x1, x0
        0xAA0B03E0,   # mov  x0, x11
        0xD61F0180,   # br   x12
    ]


def build(table_va):
    out = bytearray(SPAN)
    impl_va = table_va + TABLE_SIZE
    for i in range(NSLOTS):
        stub_va = table_va + i * 8
        struct.pack_into('<II', out, i * 8, adr(9, 0), b(stub_va + 4, impl_va))
    off = TABLE_SIZE
    for w in impl_words():
        struct.pack_into('<I', out, off, w)
        off += 4
    return out


def apply():
    buf = rd(SUB15)
    va = scan(buf, SPAN)
    if va is None:
        print('no free zero window')
        return 1
    table = build(va)
    for addr, size, foff, _ in mappings(buf):
        if addr <= va < addr + size:
            off = foff + (va - addr)
            break
    buf[off:off + SPAN] = table
    with open(SUB15, 'wb') as f:
        f.write(buf)
    print('table at VA 0x%x (file 0x%x), impl at 0x%x' % (va, off, va + TABLE_SIZE))
    return 0


def restore():
    buf = rd(BAK)
    with open(SUB15, 'wb') as f:
        f.write(buf)
    print('restored .15 from backup')
    return 0


def main(argv):
    if '--restore' in argv:
        return restore()
    if '--apply' in argv:
        return apply()
    buf = rd(BAK)
    va = scan(buf, SPAN)
    print('candidate 0x%x' % va if va else 'no candidate')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
