"""Name the import each stub entry calls, from the chained fixups.

usage: stubnames.py FILE [ADDR ...]

Prints 'VA section got VA symbol' for every stub, or only for the VAs given.
"""

import struct
import sys

LC_SEGMENT_64 = 0x19
LC_DYLD_CHAINED_FIXUPS = 0x80000034

ARM64E_FAMILY = (1, 7, 9, 10, 12)


def load(path):
    d = open(path, 'rb').read()
    ncmds = struct.unpack_from('<I', d, 16)[0]
    off = 32
    segs, secs, fix = [], [], None
    for _ in range(ncmds):
        cmd, size = struct.unpack_from('<II', d, off)
        if cmd == LC_SEGMENT_64:
            name = d[off + 8:off + 24].rstrip(b'\0').decode()
            vmaddr, vmsize, fileoff, filesize = struct.unpack_from('<QQQQ', d, off + 24)
            segs.append(dict(name=name, vmaddr=vmaddr, vmsize=vmsize,
                             fileoff=fileoff, filesize=filesize))
            nsects = struct.unpack_from('<I', d, off + 64)[0]
            so = off + 72
            for _ in range(nsects):
                sect = d[so:so + 16].rstrip(b'\0').decode()
                addr, sz = struct.unpack_from('<QQ', d, so + 32)
                secs.append((sect, addr, sz))
                so += 80
        elif cmd == LC_DYLD_CHAINED_FIXUPS:
            dataoff, datasize = struct.unpack_from('<II', d, off + 8)
            fix = (dataoff, datasize)
        off += size
    return d, segs, secs, fix


def va_to_off(segs, va):
    for s in segs:
        if s['vmaddr'] <= va < s['vmaddr'] + s['filesize']:
            return s['fileoff'] + (va - s['vmaddr'])
    return None


def read_imports(blob):
    version, starts_off, imports_off, symbols_off, count, fmt = struct.unpack_from('<6I', blob, 0)
    names = []
    for i in range(count):
        if fmt == 1:
            raw = struct.unpack_from('<I', blob, imports_off + i * 4)[0]
            name_off = raw >> 9
        elif fmt == 2:
            raw = struct.unpack_from('<I', blob, imports_off + i * 4)[0]
            name_off = raw >> 9
        elif fmt == 3:
            raw = struct.unpack_from('<Q', blob, imports_off + i * 8)[0]
            name_off = raw & 0xFFFFFFFF
        else:
            raise SystemExit('imports_format %d' % fmt)
        start = symbols_off + name_off
        end = blob.index(b'\0', start)
        names.append(blob[start:end].decode('latin1'))
    return names, starts_off


def bind_at(d, segs, blob, starts_off, base, va):
    """Which import does the chained pointer at VA bind (None if not a bind)."""
    seg_count = struct.unpack_from('<I', blob, starts_off)[0]
    infos = struct.unpack_from('<%dI' % seg_count, blob, starts_off + 4)
    for info in infos:
        if info == 0:
            continue
        rec = starts_off + info
        page_size, ptr_format, seg_offset, max_valid, page_count = struct.unpack_from(
            '<HHQIH', blob, rec + 4)
        seg_va = base + seg_offset
        if not (seg_va <= va < seg_va + page_count * page_size):
            continue
        off = va_to_off(segs, va)
        if off is None:
            return None
        raw = struct.unpack_from('<Q', d, off)[0]
        if ptr_format in ARM64E_FAMILY:
            is_bind = (raw >> 62) & 1
            ordinal = raw & (0xFFFFFF if ptr_format == 12 else 0xFFFF)
        else:
            is_bind = (raw >> 63) & 1
            ordinal = raw & 0xFFFFFF
        return ordinal if is_bind else None
    return None


def main(argv):
    path = argv[1]
    want = {int(a, 0) for a in argv[2:]}
    d, segs, secs, fix = load(path)
    if not fix:
        raise SystemExit('no chained fixups')
    blob = d[fix[0]:fix[0] + fix[1]]
    names, starts_off = read_imports(blob)
    for sname, sva, ssize in secs:
        if sname not in ('__stubs', '__auth_stubs'):
            continue
        step = 16 if sname == '__auth_stubs' else 12
        for i in range(ssize // step):
            sv = sva + i * step
            off = va_to_off(segs, sv)
            if off is None:
                continue
            ins = struct.unpack_from('<4I', d, off)
            first, second, third = ins[0], ins[1], ins[2]
            if (first & 0x9F000000) != 0x90000000:
                continue
            immlo = (first >> 29) & 3
            immhi = (first >> 5) & 0x7FFFF
            imm = immhi << 2 | immlo
            if imm & (1 << 20):
                imm -= 1 << 21
            page = (sv & ~0xFFF) + (imm << 12)
            got = None
            if (second & 0xFF800000) == 0x91000000:            # add x17, x17, #imm12
                got = page + ((second >> 10) & 0xFFF)
                if (third & 0xFFC00000) == 0xF9400000:         # ldr x16, [x17, #off]
                    got += ((third >> 10) & 0xFFF) * 8
            elif (second & 0xFFC00000) == 0xF9400000:          # ldr x16, [x17, #off]
                got = page + ((second >> 10) & 0xFFF) * 8
            elif (second & 0xFFC00000) == 0xB9400000:
                got = page + ((second >> 10) & 0xFFF) * 4
            if got is None:
                continue
            ordn = bind_at(d, segs, blob, starts_off, [s for s in segs if s["name"] == "__TEXT"][0]["vmaddr"], got)
            nm = names[ordn] if ordn is not None else '?'
            if want and sv not in want and got not in want:
                continue
            print('0x%x %-12s got 0x%x %s' % (sv, sname, got, nm))


if __name__ == '__main__':
    main(sys.argv)
