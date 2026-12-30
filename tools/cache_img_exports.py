"""List exported symbols of an image inside the split dyld shared cache.

usage: cache_img_exports.py IMAGE_BASE_VA [FILTER_SUBSTR]

Reads the mach header at IMAGE_BASE_VA out of whichever subcache maps it,
then walks the export trie (LC_DYLD_EXPORTS_TRIE / LC_DYLD_INFO) stored in the
.dyldlinkedit subcache at the file offset the load command names. Symbol
addresses are reported as absolute VAs (image base + trie address).
"""
import os
import struct
import sys

D = r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld"

LC_DYLD_INFO = 0x22
LC_DYLD_INFO_ONLY = 0x80000022
LC_DYLD_EXPORTS_TRIE = 0x80000033


def subcaches():
    out = []
    for name in sorted(os.listdir(D)):
        p = os.path.join(D, name)
        if not os.path.isfile(p) or os.path.getsize(p) < 0x100:
            continue
        with open(p, 'rb') as f:
            head = f.read(0x4000)
        if not head.startswith(b'dyld_v1'):
            continue
        moff, mcnt = struct.unpack_from('<II', head, 0x10)
        maps = []
        for i in range(mcnt):
            o = moff + i * 32
            if o + 32 > len(head):
                break
            addr, size, foff = struct.unpack_from('<QQQ', head, o)
            prot = struct.unpack_from('<I', head, o + 28)[0]
            maps.append((addr, size, foff, prot))
        out.append((p, maps))
    return out


def read_va(subs, va, n):
    for p, maps in subs:
        for addr, size, foff, prot in maps:
            if addr <= va < addr + size:
                off = foff + (va - addr)
                with open(p, 'rb') as f:
                    f.seek(off)
                    return f.read(n)
    return None


def read_file_off(subs, name_hint, off, n):
    for p, maps in subs:
        base = os.path.basename(p)
        if name_hint and name_hint not in base:
            continue
        if os.path.getsize(p) >= off + n:
            with open(p, 'rb') as f:
                f.seek(off)
                return f.read(n)
    return None


def uleb(d, p):
    r = 0
    s = 0
    while True:
        b = d[p]
        p += 1
        r |= (b & 0x7F) << s
        if not (b & 0x80):
            return r, p
        s += 7


def parse_trie(d, off, size):
    end = off + size
    out = []
    stack = [(off, '')]
    guard = 0
    while stack and guard < 200000:
        guard += 1
        node, pfx = stack.pop()
        p = node
        term, p = uleb(d, p)
        if term:
            tstart = p
            flags, p = uleb(d, p)
            addr = 0
            if not (flags & 0x08):
                if flags & 0x10:
                    addr, p = uleb(d, p)
                addr, p = uleb(d, p)
            out.append((pfx, flags, addr))
            p = tstart + term
        if p >= end:
            continue
        nchild = d[p]
        p += 1
        for _ in range(nchild):
            z = d.find(b'\x00', p, end)
            if z < 0:
                break
            label = d[p:z].decode('utf-8', 'replace')
            p = z + 1
            child, p = uleb(d, p)
            stack.append((off + child, pfx + label))
    return out


def main():
    base = int(sys.argv[1], 16)
    filt = sys.argv[2] if len(sys.argv) > 2 else ''
    subs = subcaches()
    hdr = read_va(subs, base, 0x4000)
    if hdr is None:
        print('no mapping for 0x%x' % base)
        return
    magic, cputype, cpusub, ftype, ncmds, sizeofcmds, flags = struct.unpack_from('<IiiIIII', hdr, 0)
    print('image 0x%x magic %08x ncmds %d' % (base, magic, ncmds))
    off = 32
    trie = None
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from('<II', hdr, off)
        if cmd == LC_DYLD_EXPORTS_TRIE:
            do, ds = struct.unpack_from('<II', hdr, off + 8)
            trie = (do, ds)
        elif cmd in (LC_DYLD_INFO, LC_DYLD_INFO_ONLY):
            eo, es = struct.unpack_from('<II', hdr, off + 40)
            if es:
                trie = (eo, es)
        off += cmdsize
    if not trie:
        print('no export trie')
        return
    print('trie off 0x%x size 0x%x' % trie)
    blob = read_file_off(subs, 'dyldlinkedit', trie[0], trie[1])
    if blob is None:
        print('cannot read trie bytes')
        return
    syms = parse_trie(blob, 0, trie[1])
    print('symbols %d' % len(syms))
    rows = sorted(((base + a, n, f) for n, f, a in syms))
    for va, name, fl in rows:
        if filt and filt not in name:
            continue
        print('0x%x %-60s flags 0x%x' % (va, name, fl))


main()
