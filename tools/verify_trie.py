#!/usr/bin/env python3
"""Verify the export trie (and symtab) of a Mach-O dylib.

usage: verify_trie.py FILE [NAMES...]

Walks LC_DYLD_INFO(_ONLY).export_off/size or LC_DYLD_EXPORTS_TRIE and prints
every terminal symbol with its address, so a hand-built trampoline dylib can be
checked against what dyld's dlsym would look up.
"""
import struct
import sys

LC_DYLD_INFO = 0x22
LC_DYLD_INFO_ONLY = 0x22 | 0x80000000
LC_DYLD_EXPORTS_TRIE = 0x33 | 0x80000000
LC_SYMTAB = 0x2


def uleb(data, pos):
    result = shift = 0
    while True:
        b = data[pos]
        pos += 1
        result |= (b & 0x7f) << shift
        if not b & 0x80:
            return result, pos
        shift += 7


def walk(data, start, end, path, out, depth=0):
    if depth > 200:
        return
    pos = start
    try:
        terminal, pos = uleb(data, pos)
    except IndexError:
        return
    if terminal:
        payload = pos
        flags, pos = uleb(data, pos)
        if flags & 0x08:            # EXPORT_SYMBOL_FLAGS_REEXPORT
            _ordinal, pos = uleb(data, pos)
            addr = 0
        else:
            addr, pos = uleb(data, pos)
        pos = payload + terminal
        out.append((path, addr))
    if pos >= end:
        return
    nchildren = data[pos]
    pos += 1
    for _ in range(nchildren):
        if data[pos] == 0:
            label = path
            pos += 1
        else:
            try:
                stop = data.index(b'\0', pos, end)
            except ValueError:
                return
            label = path + data[pos:stop].decode('latin-1')
            pos = stop + 1
        try:
            child, pos = uleb(data, pos)
        except IndexError:
            return
        walk(data, child, end, label, out, depth + 1)


def main(argv):
    path = argv[1]
    want = argv[2:]
    blob = open(path, 'rb').read()
    magic, cputype, cpusub, ftype, ncmds, sizeofcmds, flags = struct.unpack_from('<7I', blob, 0)
    print('magic %08x cputype %08x cpusub %08x ftype %d ncmds %d flags %08x size %d'
          % (magic, cputype, cpusub, ftype, ncmds, flags, len(blob)))
    off = 32
    segs = []
    trie = None
    symtab = None
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from('<II', blob, off)
        if cmd == LC_DYLD_INFO or cmd == LC_DYLD_INFO_ONLY:
            fields = struct.unpack_from('<10I', blob, off + 8)
            print('LC_DYLD_INFO export_off 0x%x size 0x%x' % (fields[8], fields[9]))
            trie = (fields[8], fields[9])
        elif cmd == LC_DYLD_EXPORTS_TRIE:
            doff, dsize = struct.unpack_from('<II', blob, off + 8)
            print('LC_DYLD_EXPORTS_TRIE off 0x%x size 0x%x' % (doff, dsize))
            trie = (doff, dsize)
        elif cmd == LC_SYMTAB:
            symoff, nsyms, stroff, strsize = struct.unpack_from('<4I', blob, off + 8)
            print('LC_SYMTAB symoff 0x%x nsyms %d stroff 0x%x strsize %d' % (symoff, nsyms, stroff, strsize))
            symtab = (symoff, nsyms, stroff)
        elif cmd in (0x19, 0x1):
            name = blob[off + 8:off + 24].rstrip(b'\0').decode('latin-1')
            vmaddr, vmsize, fileoff, filesize = struct.unpack_from('<4Q', blob, off + 24)
            maxprot, initprot, nsects, sflags = struct.unpack_from('<4I', blob, off + 56)
            segs.append((name, vmaddr, vmsize, fileoff, filesize, initprot))
        off += cmdsize
    for s in segs:
        print('seg %-12s vmaddr 0x%x vmsize 0x%x file 0x%x size 0x%x prot %d' % s)
    if symtab:
        symoff, nsyms, stroff = symtab
        for i in range(nsyms):
            strx, ntype, sect, desc, value = struct.unpack_from('<IBBHI', blob, symoff + i * 16)
            end = blob.index(b'\0', stroff + strx)
            name = blob[stroff + strx:end].decode('latin-1')
            print('nlist %-32s type %02x sect %d value 0x%x' % (name, ntype, sect, value))
    if trie:
        out = []
        walk(blob, trie[0], trie[0] + trie[1], '', out)
        print('trie symbols: %d' % len(out))
        for name, addr in out:
            mark = ''
            if name in want:
                mark = '  <== wanted'
            print('  %-32s 0x%x%s' % (name, addr, mark))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
