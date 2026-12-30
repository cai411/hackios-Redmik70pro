#!/usr/bin/env python3
"""Install a console-dumping cave into any split dyld shared cache sub-file.

Generic version of patch_cache_path.py: the caller names the sub-file, its
backup, the patch site VA, the continuation VA and the original word, so the
same tool can probe .01 (libobjc) as well as .15 (BaseBoardUI).

  python tools/patch_cache_probe.py --build tools/cave_probe.s
  python tools/patch_cache_probe.py --site 0x180424c2c --cont 0x180424c30 \
      --orig 0xf9400290 --sub 01 tools/cave_probe.o
  python tools/patch_cache_probe.py --sub 01 --restore
"""
import hashlib
import os
import shutil
import struct
import subprocess
import sys

TREE = r"D:\ios\work\image-tree-prune-lcl-candidate"
CACHE_DIR = os.path.join(TREE, r"System\Library\Caches\com.apple.dyld")
CLANG = r"C:\msys64\ucrt64\bin\clang.exe"

B = 0x14000000
NOP = 0xD503201F
LIMIT = 0x07FFFFFC


def subcache(sub):
    return os.path.join(CACHE_DIR, 'dyld_shared_cache_arm64e.' + sub)


def backup(sub):
    return os.path.join(r"D:\ios\work\backup", 'dyld_shared_cache_arm64e.%s.orig' % sub)


def text_of(obj):
    d = open(obj, 'rb').read()
    magic, = struct.unpack_from('<I', d, 0)
    assert magic == 0xFEEDFACF, hex(magic)
    ncmds, = struct.unpack_from('<I', d, 16)
    off = 32
    for _ in range(ncmds):
        cmd, size = struct.unpack_from('<II', d, off)
        if cmd == 0x19:
            nsects, = struct.unpack_from('<I', d, off + 64)
            soff = off + 72
            for _s in range(nsects):
                sect = d[soff:soff + 16].rstrip(b'\0').decode()
                addr, sz = struct.unpack_from('<QQ', d, soff + 32)
                foff, = struct.unpack_from('<I', d, soff + 48)
                if sect == '_cave' or sect == '__text':
                    return d[foff:foff + sz]
                soff += 80
        off += size
    raise SystemExit('no __text')


def build(asm):
    obj = os.path.splitext(asm)[0] + '.o'
    subprocess.check_call([CLANG, '--target=arm64-apple-ios16.0', '-c', '-O2', asm, '-o', obj])
    print('built', obj)
    return obj


def b_at(pc, target):
    delta = target - pc
    assert abs(delta) <= LIMIT, '%x out of b range' % delta
    assert delta % 4 == 0
    return B | ((delta >> 2) & 0x3FFFFFF)


def find_cave(d, need, seg_va, near, lo, hi):
    best = None
    pos = 0
    total = need + 0x40
    while True:
        i = d.find(b'\x00' * 0x100, pos)
        if i < 0:
            break
        if i % 4:
            i += 4 - (i % 4)
        win = bytes(d[i:i + total])
        if len(win) == total and not win.strip(b'\x00'):
            va = seg_va + i
            if lo <= va <= hi and abs(va - near) <= LIMIT:
                if best is None or abs(va - near) < abs(best[0] + seg_va - near):
                    best = (i, total)
        pos = i + 0x100
    return best


def main(argv):
    args = dict()
    rest = []
    i = 1
    while i < len(argv):
        a = argv[i]
        if a == '--build':
            args['build'] = argv[i + 1]
            i += 2
        elif a.startswith('--'):
            args[a[2:]] = argv[i + 1]
            i += 2
        else:
            rest.append(a)
            i += 1

    if 'build' in args:
        build(args['build'])
        return 0

    sub = args.get('sub', '01')
    path = subcache(sub)
    bpath = backup(sub)

    if 'restore' in args:
        shutil.copyfile(bpath, path)
        print('restored', path, hashlib.sha256(open(path, 'rb').read()).hexdigest().upper())
        return 0

    site = int(args['site'], 16)
    cont = int(args['cont'], 16)
    orig = int(args['orig'], 16)
    seg_va = int(args.get('segva', '0x180400000'), 16)
    lo = int(args.get('lo', hex(seg_va)), 16)
    hi = int(args.get('hi', hex(seg_va + 0x7d34000)), 16)
    obj = rest[0] if rest else r'tools\cave_probe.o'

    code = bytearray(text_of(obj))
    print('cave code %d bytes' % len(code))
    nops = [k for k in range(0, len(code) - 3, 4) if struct.unpack_from('<I', code, k)[0] == NOP]
    assert len(nops) == 1, nops
    nop_off = nops[0]

    if not os.path.exists(bpath):
        shutil.copyfile(path, bpath)
        print('backup ->', bpath)

    d = bytearray(open(path, 'rb').read())
    cave = find_cave(d, len(code), seg_va, cont, lo, hi)
    if not cave:
        raise SystemExit('no cave window found')
    cfo, room = cave
    print('cave file off 0x%x (va 0x%x) room 0x%x' % (cfo, seg_va + cfo, room))

    enc = b_at(seg_va + cfo + nop_off, cont)
    struct.pack_into('<I', code, nop_off, enc)
    print('cave tail branch 0x%x -> 0x%x enc %08x' % (seg_va + cfo + nop_off, cont, enc))
    assert d[cfo:cfo + len(code)] == b'\0' * len(code), 'cave window not zero'
    d[cfo:cfo + len(code)] = code

    sfo = site - seg_va
    old, = struct.unpack_from('<I', d, sfo)
    assert old == orig, 'site word %08x != expected %08x' % (old, orig)
    site_enc = b_at(site, seg_va + cfo)
    struct.pack_into('<I', d, sfo, site_enc)
    print('site 0x%x %08x -> %08x' % (site, old, site_enc))
    open(path, 'wb').write(bytes(d))
    print('written %d bytes sha256 %s' % (len(d), hashlib.sha256(bytes(d)).hexdigest().upper()))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
