"""List exports of a standalone Mach-O file (correct export-trie walker).

usage: macho_exports.py FILE
"""
import struct
import sys

LC_DYLD_INFO = 0x22
LC_DYLD_INFO_ONLY = 0x80000022
LC_DYLD_EXPORTS_TRIE = 0x80000033
LC_DYLD_CHAINED_FIXUPS = 0x80000034
LC_CODE_SIGNATURE = 0x1D
LC_UUID = 0x1B
LC_ID_DYLIB = 0xD
LC_BUILD_VERSION = 0x32
LC_SEGMENT_64 = 0x19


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
    """Return list of (name, flags, address)."""
    end = off + size
    out = []
    stack = [(off, '')]
    guard = 0
    while stack and guard < 100000:
        guard += 1
        node, pfx = stack.pop()
        p = node
        term, p = uleb(d, p)
        if term:
            tstart = p
            flags, p = uleb(d, p)
            addr = 0
            if not (flags & 0x08):  # not a re-export
                if flags & 0x10:  # stub-and-resolver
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
    path = sys.argv[1]
    d = open(path, 'rb').read()
    magic, cputype, cpusub, ftype, ncmds, sizeofcmds, flags = struct.unpack_from('<IiiIIII', d, 0)
    print('magic %08x cputype %08x cpusub %08x ftype %d ncmds %d flags %08x' %
          (magic, cputype & 0xFFFFFFFF, cpusub & 0xFFFFFFFF, ftype, ncmds, flags))
    off = 32
    trie = None
    texts = []
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from('<II', d, off)
        if cmd == LC_DYLD_EXPORTS_TRIE:
            do, ds = struct.unpack_from('<II', d, off + 8)
            print('LC_DYLD_EXPORTS_TRIE off 0x%x size 0x%x' % (do, ds))
            trie = (do, ds)
        elif cmd in (LC_DYLD_INFO, LC_DYLD_INFO_ONLY):
            eo, es = struct.unpack_from('<II', d, off + 40)
            print('LC_DYLD_INFO export off 0x%x size 0x%x' % (eo, es))
            if es:
                trie = (eo, es)
        elif cmd == LC_DYLD_CHAINED_FIXUPS:
            print('LC_DYLD_CHAINED_FIXUPS')
        elif cmd == LC_CODE_SIGNATURE:
            do, ds = struct.unpack_from('<II', d, off + 8)
            print('LC_CODE_SIGNATURE off 0x%x size 0x%x' % (do, ds))
        elif cmd == LC_UUID:
            print('LC_UUID %s' % d[off + 8:off + 24].hex())
        elif cmd == LC_ID_DYLIB:
            no = struct.unpack_from('<I', d, off + 8)[0]
            print('LC_ID_DYLIB %s' % d[off + no:off + cmdsize].split(b'\x00')[0].decode())
        elif cmd == LC_BUILD_VERSION:
            plat, minos, sdk = struct.unpack_from('<III', d, off + 8)
            print('LC_BUILD_VERSION plat %d min 0x%x sdk 0x%x' % (plat, minos, sdk))
        elif cmd == LC_SEGMENT_64:
            name = d[off + 8:off + 24].split(b'\x00')[0].decode()
            vmaddr, vmsize, foff, fsize = struct.unpack_from('<QQQQ', d, off + 24)
            maxp, initp = struct.unpack_from('<ii', d, off + 56)
            print('SEG %-16s vm 0x%x+0x%x file 0x%x+0x%x prot %d/%d' %
                  (name, vmaddr, vmsize, foff, fsize, initp, maxp))
            if name == '__TEXT':
                texts.append((vmaddr, foff, fsize))
        off += cmdsize
    if not trie:
        print('no export trie')
        return
    for name, flags, addr in parse_trie(d, trie[0], trie[1]):
        print('export %-42s flags 0x%x addr 0x%x' % (name, flags, addr))


main()
