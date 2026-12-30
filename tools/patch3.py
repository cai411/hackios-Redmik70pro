#!/usr/bin/env python3
"""Mapping-aware dyld shared cache cave patcher (any subcache).

Usage:
  patch3.py --sub 03 --site 0x18fe6e454 --cont 0x18fe6e458 --orig 790640f9 cave.o
  patch3.py --sub 03 --restore

The cave object is a Mach-O holding the code in __text.  Exactly one `nop`
in it is rewritten into `b cont`; the site word is rewritten into `bl cave`.
VA->file mapping uses the subcache's own mapping table, so it works on
any subcache, not just .01.
"""
import hashlib
import os
import shutil
import struct
import sys

CACHE_DIR = r'D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld'
BACKUP_DIR = r'D:\ios\work\backup'
NOP = 0xd503201f


def subcache(sub):
    return os.path.join(CACHE_DIR, 'dyld_shared_cache_arm64e.%s' % sub)


def backup(sub):
    return os.path.join(BACKUP_DIR, 'dyld_shared_cache_arm64e.%s.orig' % sub)


def mappings(d):
    magic = d[0:4]
    assert magic in (b'dyld', b'dyld_v1'), magic
    moff = struct.unpack_from('<I', d, 0x10)[0]
    n = struct.unpack_from('<I', d, 0x14)[0]
    out = []
    for i in range(n):
        va, sz, fo = struct.unpack_from('<QQQ', d, moff + i * 0x20)
        out.append((va, sz, fo))
    return out


def va_to_off(maps, va, size=4):
    for (va0, sz, fo) in maps:
        if va0 <= va and va + size <= va0 + sz:
            return fo + (va - va0)
    return None


def off_to_va(maps, off):
    for (va0, sz, fo) in maps:
        if fo and fo <= off < fo + sz:
            return va0 + (off - fo)
        if fo == 0 and off < sz:
            return va0 + off
    return None


def text_of(obj):
    d = open(obj, 'rb').read()
    magic = struct.unpack_from('<I', d, 0)[0]
    assert magic == 0xfeedfacf, hex(magic)
    ncmds = struct.unpack_from('<I', d, 16)[0]
    off = 32
    for _ in range(ncmds):
        cmd, size = struct.unpack_from('<II', d, off)
        if cmd == 0x19:  # LC_SEGMENT_64
            nsects = struct.unpack_from('<I', d, off + 64)[0]
            so = off + 72
            for _s in range(nsects):
                sect = d[so:so + 16].split(b'\0')[0].decode()
                addr, sz = struct.unpack_from('<QQ', d, so + 32)
                foff = struct.unpack_from('<I', d, so + 48)[0]
                if sect == '__text':
                    return d[foff:foff + sz]
                so += 80
        off += size
    raise SystemExit('no __text in %s' % obj)


def b_at(pc, target, opcode=0x14000000):
    delta = target - pc
    assert delta % 4 == 0, 'unaligned branch %#x -> %#x' % (pc, target)
    assert -(1 << 27) <= delta < (1 << 27), 'branch out of range %#x -> %#x' % (pc, target)
    return opcode | ((delta >> 2) & 0x3ffffff)


def find_cave(d, maps, need, site, lo=None, hi=None):
    """Find a zero run of >= need bytes in a readable mapping near site."""
    cands = []
    for (va0, sz, fo) in maps:
        if sz < need:
            continue
        if lo is not None and (va0 + sz < lo or va0 > hi):
            continue
        if abs(va0 + sz // 2 - site) > 0x7000000:
            continue
        cands.append((abs(va0 + sz // 2 - site), va0, sz, fo))
    for _, va0, sz, fo in sorted(cands):
        blob = d[fo:fo + sz]
        run = 0
        start = 0
        begin = 0x20000 if fo == 0 else 0   # never touch the cache header
        for i in range(begin, len(blob) - 3, 4):
            if blob[i:i + 4] == b'\0\0\0\0':
                if run == 0:
                    start = i
                run += 4
                if run >= need:
                    va = va0 + start
                    if -(1 << 27) <= site - va < (1 << 27):
                        return fo + start, va, sz - start
            else:
                run = 0
    return None


def main(argv):
    args = {}
    rest = []
    i = 1
    while i < len(argv):
        a = argv[i]
        if a.startswith('--'):
            if a == '--restore':
                args['restore'] = '1'
                i += 1
            else:
                args[a[2:]] = argv[i + 1]
                i += 2
        else:
            rest.append(a)
            i += 1

    sub = args.get('sub', '01')
    path = subcache(sub)
    bpath = backup(sub)

    if 'restore' in args:
        shutil.copyfile(bpath, path)
        print('restored', path)
        return 0

    if not os.path.exists(bpath):
        shutil.copyfile(path, bpath)
        print('backup ->', bpath)

    d = bytearray(open(path, 'rb').read())
    maps = mappings(d)

    site = int(args['site'], 16)
    cont = int(args['cont'], 16)
    orig = int(args['orig'], 16)
    obj = rest[0] if rest else r'tools\cave_probe.o'

    code = bytearray(text_of(obj))
    print('cave code %d bytes' % len(code))
    nops = [k for k in range(0, len(code) - 3, 4) if struct.unpack_from('<I', code, k)[0] == NOP]
    assert len(nops) == 1, 'need exactly one nop placeholder, got %s' % nops
    nop_off = nops[0]

    if 'cave' in args:
        cva = int(args['cave'], 16)
        cfo = va_to_off(maps, cva)
        assert cfo is not None, 'cave va %#x not mapped' % cva
        room = len(d) - cfo
        print('cave (explicit) va 0x%x file off 0x%x' % (cva, cfo))
    else:
        cave = find_cave(d, maps, len(code) + 16, site)
        if not cave:
            raise SystemExit('no cave window found')
        cfo, cva, room = cave
        print('cave file off 0x%x (va 0x%x) room 0x%x dist 0x%x'
              % (cfo, cva, room, abs(site - cva)))

    enc = b_at(cva + nop_off, cont)
    struct.pack_into('<I', code, nop_off, enc)
    print('cave tail branch 0x%x -> 0x%x enc %08x' % (cva + nop_off, cont, enc))
    assert d[cfo:cfo + len(code)] == b'\0' * len(code), 'cave window not zero'
    d[cfo:cfo + len(code)] = code

    sfo = va_to_off(maps, site)
    assert sfo is not None, 'site not mapped'
    old, = struct.unpack_from('<I', d, sfo)
    swapped = struct.unpack('<I', struct.pack('>I', orig))[0]
    assert old in (orig, swapped), 'site word %08x != expected %08x' % (old, orig)
    site_enc = b_at(site, cva, 0x94000000)
    struct.pack_into('<I', d, sfo, site_enc)
    print('site 0x%x %08x -> %08x' % (site, old, site_enc))

    open(path, 'wb').write(bytes(d))
    print('written %d bytes sha256 %s'
          % (len(d), hashlib.sha256(bytes(d)).hexdigest().upper()))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
