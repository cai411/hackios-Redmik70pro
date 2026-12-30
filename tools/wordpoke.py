#!/usr/bin/env python3
"""Overwrite one aligned 4-byte word in a dyld shared cache subcache.

usage: wordpoke.py SUBCACHE_FILE VA HEXWORD [--expect HEXOLD]

VA is converted with the same rule the rest of the tooling uses for the
arm64e caches in this tree: the subcache is mapped 1:1 and its first mapping
starts at a base recorded in its own header, so we look the mapping up.
"""
import struct
import sys


def mappings(buf):
    mo, mc = struct.unpack_from('<II', buf, 0x10)
    out = []
    for i in range(mc):
        o = mo + i * 32
        addr, size, foff, prot = struct.unpack_from('<QQQ4xI4x', buf, o)
        out.append((addr, size, foff, prot))
    return out


def main(argv):
    if len(argv) < 4:
        print(__doc__)
        return 2
    path, va, word = argv[1], int(argv[2], 16), int(argv[3], 16)
    expect = None
    if '--expect' in argv:
        expect = int(argv[argv.index('--expect') + 1], 16)
    with open(path, 'r+b') as f:
        buf = f.read(0x1000)
        f.seek(0)
        for addr, size, foff, prot in mappings(buf):
            if addr <= va < addr + size:
                off = foff + (va - addr)
                break
        else:
            print('VA 0x%x not mapped' % va)
            return 1
        f.seek(off)
        old = struct.unpack('<I', f.read(4))[0]
        if expect is not None and old != expect:
            print('word 0x%08x != expected 0x%08x' % (old, expect))
            return 1
        f.seek(off)
        f.write(struct.pack('<I', word))
    print('VA 0x%x file 0x%x: %08x -> %08x' % (va, off, old, word))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
