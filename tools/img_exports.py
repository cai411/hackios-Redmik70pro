"""List a cached image's exported symbols (Mach-O export trie).

usage: img_exports.py IMAGE_BASE_VA [MIN_VA MAX_VA]
Reads the mach header at IMAGE_BASE_VA from the dyld shared cache in the tree,
finds LC_DYLD_INFO_ONLY export table (or LC_DYLD_EXPORTS_TRIE) and walks the
trie, printing "VA name" for symbols inside MIN_VA..MAX_VA.
"""
import struct, os, sys

D = r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld"


def maps():
    out = []
    for name in [None] + ['.%02d' % i for i in range(1, 40)]:
        p = os.path.join(D, 'dyld_shared_cache_arm64e' + (name or ''))
        if not os.path.isfile(p):
            continue
        with open(p, 'rb') as f:
            head = f.read(0x40)
        if head[:7] != b'dyld_v1':
            continue
        moff, mcnt = struct.unpack_from('<II', head, 0x10)
        if not moff or not mcnt:
            continue
        with open(p, 'rb') as f:
            f.seek(moff)
            raw = f.read(mcnt * 32)
        for i in range(mcnt):
            a, s, fo, mp, ip = struct.unpack_from('<QQQII', raw, i * 32)
            if s:
                out.append((a, s, fo, ip, p))
    return out


MAPS = maps()


def locate(va):
    for a, s, fo, ip, p in MAPS:
        if a <= va < a + s:
            return a, s, fo, ip, p
    return None


def read_file_off(path, off, n):
    with open(path, 'rb') as f:
        f.seek(off)
        return f.read(n)


def read_va(va, n):
    hit = locate(va)
    if not hit:
        return None
    a, s, fo, ip, p = hit
    return read_file_off(p, fo + (va - a), min(n, a + s - va))


def walk_trie(blob, base_va, want_min, want_max):
    out = []

    def rec(off, prefix):
        if off >= len(blob):
            return
        term = blob[off]
        p = off + 1
        if term & 0x80:
            return
        if term:
            got = blob[p:p + term].decode('latin-1')
            p += term
        else:
            got = ''
        name = prefix + got
        uleb = 0
        shift = 0
        while True:
            b = blob[p]
            p += 1
            uleb |= (b & 0x7f) << shift
            shift += 7
            if not b & 0x80:
                break
        flags = uleb
        if flags & 0x08:  # EXPORT_SYMBOL_FLAGS_REEXPORT
            uleb = 0
            shift = 0
            while True:
                b = blob[p]
                p += 1
                uleb |= (b & 0x7f) << shift
                shift += 7
                if not b & 0x80:
                    break
            # ordinal, then C string
            q = p
            while q < len(blob) and blob[q]:
                q += 1
            return
        uleb = 0
        shift = 0
        while True:
            b = blob[p]
            p += 1
            uleb |= (b & 0x7f) << shift
            shift += 7
            if not b & 0x80:
                break
        addr = base_va + 0  # resolved below by caller offset
        out.append((name, flags, uleb))
        if p >= len(blob):
            return
        nchild = blob[p]
        p += 1
        for _ in range(nchild):
            edge = blob[p]
            p += 1
            uleb = 0
            shift = 0
            while True:
                b = blob[p]
                p += 1
                uleb |= (b & 0x7f) << shift
                shift += 7
                if not b & 0x80:
                    break
            rec(uleb, name + chr(edge) if edge else name)

    # children of the root are reached differently: root node has no edge label
    def rec2(off, prefix):
        if off >= len(blob):
            return
        term = blob[off]
        p = off + 1
        name = prefix
        if term and not term & 0x80:
            name = prefix + blob[p:p + term].decode('latin-1')
            p += term
        flags = 0
        if term:
            uleb = 0
            shift = 0
            while p < len(blob):
                b = blob[p]
                p += 1
                uleb |= (b & 0x7f) << shift
                shift += 7
                if not b & 0x80:
                    break
            flags = uleb
            if flags & 0x08:
                return
            uleb = 0
            shift = 0
            while p < len(blob):
                b = blob[p]
                p += 1
                uleb |= (b & 0x7f) << shift
                shift += 7
                if not b & 0x80:
                    break
            out.append((name, flags, uleb))
        if p >= len(blob):
            return
        nchild = blob[p]
        p += 1
        for _ in range(nchild):
            edge = blob[p]
            p += 1
            uleb = 0
            shift = 0
            while p < len(blob):
                b = blob[p]
                p += 1
                uleb |= (b & 0x7f) << shift
                shift += 7
                if not b & 0x80:
                    break
            rec2(uleb, name + (chr(edge) if edge else ''))

    rec2(0, '')
    return out


def main():
    base = int(sys.argv[1], 16)
    want_min = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0
    want_max = int(sys.argv[3], 16) if len(sys.argv) > 3 else 1 << 64
    hdr = read_va(base, 0x4000)
    magic, cputype, cpusub, ft, ncmds, sizeofcmds, flags = struct.unpack_from('<IiiIIII', hdr, 0)
    print('magic %x ncmds %d' % (magic, ncmds))
    off = 32
    exp = None
    for _ in range(ncmds):
        cmd, sz = struct.unpack_from('<II', hdr, off)
        if cmd == 0x80000022:  # LC_DYLD_INFO_ONLY
            vals = struct.unpack_from('<10I', hdr, off + 8)
            exp = ('info', vals[4], vals[5])
        elif cmd == 0x80000033:  # LC_DYLD_EXPORTS_TRIE
            doff, dsize = struct.unpack_from('<II', hdr, off + 8)
            exp = ('trie', doff, dsize)
        off += sz
    print('export table', exp)
    kind, eoff, esize = exp
    blob = read_file_off(locate(base)[4], eoff, esize)
    syms = walk_trie(blob, base, want_min, want_max)
    print('symbols', len(syms))
    for name, fl, addr_off in syms:
        va = base + addr_off
        if want_min <= va < want_max:
            print('0x%x %s' % (va, name))
    return 0


if __name__ == '__main__':
    sys.exit(main())
