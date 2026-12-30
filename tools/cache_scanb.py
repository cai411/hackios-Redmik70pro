"""Scan executable mappings of a split dyld cache sub-file for BL/B/B.cond to a target VA.

Usage: cache_scanb.py <subcache file> <TARGET_VA_HEX> [LIMIT]
Prints each branch site (slid VA + raw word + kind).
"""
import struct
import sys


def mappings(path):
    d = open(path, 'rb').read(0x4000)
    moff, mcnt = struct.unpack_from('<II', d, 0x10)
    out = []
    for i in range(mcnt):
        base = moff + i * 32
        if base + 32 > len(d):
            break
        addr, size, foff = struct.unpack_from('<QQQ', d, base)
        prot = struct.unpack_from('<I', d, base + 28)[0]
        out.append((addr, size, foff, prot))
    return out


def main():
    path = sys.argv[1]
    target = int(sys.argv[2], 16)
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else 200
    f = open(path, 'rb')
    hits = []
    for addr, size, foff, prot in mappings(path):
        if not (prot & 4):
            continue
        f.seek(foff)
        data = f.read(size)
        n = len(data) & ~3
        for off in range(0, n, 4):
            w = struct.unpack_from('<I', data, off)[0]
            va = addr + off
            imm26 = w & 0x03FFFFFF
            if imm26 & 0x02000000:
                imm26 -= 0x04000000
            # B / BL (unconditional)
            if (w & 0x7C000000) == 0x14000000:
                if va + imm26 * 4 == target:
                    hits.append((va, w, 'B' if (w >> 31) == 0 else 'BL'))
            # B.cond: 0101 0100 imm19 0 cond
            elif (w & 0xFF000010) == 0x54000000:
                imm19 = (w >> 5) & 0x7FFFF
                if imm19 & 0x40000:
                    imm19 -= 0x80000
                if va + imm19 * 4 == target:
                    hits.append((va, w, 'B.cond %d' % (w & 0xF)))
            # CBZ/CBNZ 64: sf 011010 op imm19 Rt
            elif (w & 0x7E000000) == 0x34000000:
                imm19 = (w >> 5) & 0x7FFFF
                if imm19 & 0x40000:
                    imm19 -= 0x80000
                if va + imm19 * 4 == target:
                    hits.append((va, w, 'CBZ/CBNZ(%s)' % ('nz' if (w >> 24) & 1 else 'z')))
    f.close()
    for va, w, kind in hits[:limit]:
        print('0x%x  %08x  %s' % (va, w, kind))
    print('total %d' % len(hits))


main()
