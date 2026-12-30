"""Name the dyld shared cache image that holds a crashed user pc.

The kernel's crash report prints user pcs with the shared cache's slide applied,
and the slide changes per boot, so the image cannot be named offline unless the
slide is solved for.  Every image of the cache is contiguous, so the slide is the
one value that puts *all* the reported frame addresses inside some image.

usage: cache_resolve.py CACHE_DIR PC [ADDR...]
"""

import struct
import sys
import os

MAGIC = b'dyld_v1'

def mappings(data):
    (off, cnt) = struct.unpack_from('<II', data, 0x10)
    out = []
    for i in range(cnt):
        addr, size, foff, maxprot, initprot = struct.unpack_from('<QQQII', data, off + i * 32)
        out.append((addr, size, foff, initprot))
    return out

def images(data):
    """(vmaddr, file_off_of_mach_header, path) for every image in the main file."""
    (ioff, icnt) = struct.unpack_from('<II', data, 0x18)
    out = []
    for i in range(icnt):
        addr, modtime, inode, pathoff, pad = struct.unpack_from('<QQIIQ', data, ioff + i * 32)
        p = b''
        if pathoff:
            end = data.index(b'\0', pathoff)
            p = data[pathoff:end]
        out.append((addr, i * 32, p.decode('utf-8', 'replace')))
    return out

def extent(data, vmaddr, maps):
    """vmsize of the image whose __TEXT starts at vmaddr, from its segments."""
    foff = None
    for addr, size, off, prot in maps:
        if addr <= vmaddr < addr + size:
            foff = off + (vmaddr - addr)
            break
    if foff is None:
        return None
    ncmds = struct.unpack_from('<I', data, foff + 16)[0]
    p = foff + 32
    lo, hi = vmaddr, vmaddr
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from('<II', data, p)
        if cmd == 0x19:  # LC_SEGMENT_64
            segname = data[p + 8:p + 24].rstrip(b'\0')
            if segname != b'__PAGEZERO':
                saddr, ssize = struct.unpack_from('<QQ', data, p + 24)
                if ssize:
                    lo = min(lo, saddr)
                    hi = max(hi, saddr + ssize)
        p += cmdsize
    return hi - lo

def main():
    cdir = sys.argv[1]
    addrs = [int(a, 16) for a in sys.argv[2:]]
    main_file = os.path.join(cdir, 'dyld_shared_cache_arm64e')
    data = open(main_file, 'rb').read()
    if data[:7] != MAGIC:
        print('not a dyld cache')
        return 1
    maps = mappings(data)
    imgs = images(data)
    print('images %d, mappings %d' % (len(imgs), len(maps)))

    base = min(m[0] for m in maps)
    top = max(m[0] + m[1] for m in maps)
    print('cache spans %#x..%#x' % (base, top))

    # frames that live in the cache's address space are slid by the cache slide;
    # frames above it are elsewhere (the executable itself, the stack, libs the
    # small image mounts).  A frame is "in cache space" for a candidate slide if
    # some image holds it.
    ranges = []
    for vmaddr, _, path in imgs:
        size = extent(data, vmaddr, maps)
        if size is None:
            continue
        ranges.append((vmaddr, vmaddr + size, path))
    ranges.sort()
    print('image ranges %d' % len(ranges))

    def holder(addr):
        lo, hi = 0, len(ranges) - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            a, b, p = ranges[mid]
            if addr < a:
                hi = mid - 1
            elif addr >= b:
                lo = mid + 1
            else:
                return (a, b, p)
        return None

    # candidate slides: page aligned, matching at least the pc
    first = addrs[0]
    best = None
    seen = 0
    for vmaddr, end, path in ranges:
        want = first - vmaddr
        if want < 0 or want % 0x4000:
            continue
        slide = want
        hits, miss = [], 0
        for a in addrs:
            cand = a - slide
            if base <= cand < top:
                h = holder(cand)
                if h is None:
                    miss += 1
                else:
                    hits.append((a, cand, h[2]))
            else:
                hits.append((a, cand, '<outside cache space>'))
        seen += 1
        score = (len(hits), -miss)
        if best is None or score > best[0]:
            best = (score, slide, hits, miss)
    if best is None:
        print('no slide candidate')
        return 1
    score, slide, hits, miss = best
    print('\nslide %#x  (in-cache frames %d, unmatched %d)' % (slide, score[0], miss))
    for a, cand, path in hits:
        h = holder(cand) if base <= cand < top else None
        off = ('+%#x' % (cand - h[0])) if h else ''
        print('  %#012x -> %#012x %s %s' % (a, cand, path, off))
    return 0

if __name__ == '__main__':
    sys.exit(main())
