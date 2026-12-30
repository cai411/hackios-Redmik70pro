"""Find the shared cache slide that makes a crashed pc sit on a brk #0.

Every file of a split dyld shared cache carries its own mapping table, and each
mapping says where its bytes live in that file.  A crash reported as signal 5
with esr 0xf2000000 is a brk #0 executed at pc, so the one slide that makes the
four bytes at pc equal brk #0 is the cache's slide -- and then the mapping that
holds pc names the subcache and the file offset, which is the image's code.

The slide is a multiple of the page size, so instead of walking the 4.5 GB of
cache there are only (max slide / page) candidates to try, each one seek and a
four byte read.

usage: cache_brk.py CACHE_DIR HEXPC [HEXADDR...]
"""

import os
import struct
import sys

BRK0 = 0xD4200000
PAGE = 0x4000
MAX_SLIDE = 0x40000000

def files(cdir):
    out = [os.path.join(cdir, 'dyld_shared_cache_arm64e')]
    for name in sorted(os.listdir(cdir)):
        if name.startswith('dyld_shared_cache_arm64e.'):
            p = os.path.join(cdir, name)
            if os.path.isfile(p):
                out.append(p)
    return out

def maps_of(path):
    with open(path, 'rb') as f:
        head = f.read(0x40)
        if head[:7] != b'dyld_v1':
            return []
        moff = struct.unpack_from('<I', head, 0x10)[0]
        mcnt = struct.unpack_from('<I', head, 0x14)[0]
        if not moff or not mcnt or mcnt > 64:
            return []
        f.seek(moff)
        raw = f.read(mcnt * 32)
    out = []
    for i in range(mcnt):
        addr, size, foff, maxprot, initprot = struct.unpack_from('<QQQII', raw, i * 32)
        if size:
            out.append((addr, size, foff, initprot, path))
    return out

def main():
    cdir = sys.argv[1]
    pc = int(sys.argv[2], 16)
    others = [int(a, 16) for a in sys.argv[3:]]
    all_maps = []
    for p in files(cdir):
        all_maps.extend(maps_of(p))
    all_maps.sort()
    print('%d mappings from %d files' % (len(all_maps), len(files(cdir))))

    def locate(addr):
        for addr0, size, foff, prot, path in all_maps:
            if addr0 <= addr < addr0 + size:
                return (addr0, size, foff + (addr - addr0), prot, path)
        return None

    hits = []
    for slide in range(0, MAX_SLIDE, PAGE):
        x = pc - slide
        if x <= 0:
            break
        h = locate(x)
        if h is None or not (h[3] & 4):
            continue
        addr0, size, foff, prot, path = h
        try:
            with open(path, 'rb') as f:
                f.seek(foff)
                if struct.unpack('<I', f.read(4))[0] != BRK0:
                    continue
        except Exception:
            continue
        resolved = []
        for a in others:
            h2 = locate(a - slide)
            resolved.append((a, a - slide, os.path.basename(h2[4]) if h2 else None,
                             (h2[2] if h2 else 0)))
        hits.append((slide, path, addr0, foff, resolved))

    print('%d slide candidate(s)' % len(hits))
    for slide, path, addr0, foff, resolved in hits[:8]:
        print('\nslide %#x  pc %#x -> %s +%#x (mapping %#x, file off %#x)'
              % (slide, pc, os.path.basename(path), pc - slide - addr0, addr0, foff))
        for a, c, name, o in resolved:
            print('   %#012x -> %#012x %s %s' % (a, c, name, ('+%#x' % o) if name else ''))
    return 0 if hits else 1

if __name__ == '__main__':
    sys.exit(main())
