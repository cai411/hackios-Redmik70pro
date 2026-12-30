"""Name the symbol a dyld shared cache GOT slot binds to.

A slot in a chained-fixups cache does not hold a plain address: it holds a
packed record whose ordinal names an entry in the owning image's import table,
and that entry names a symbol in the cache's string pool.  Given a slot
address, this walks the owning segment's fixup chain to the slot, decodes the
record, and prints the symbol it binds to.

usage: cache_bind.py SUBFILE HEXSLOT [HEXSLOT...]
       (SUBFILE is a dyld_shared_cache_arm64e.NN file next to its siblings)
"""

import mmap
import os
import struct
import sys

PTR_64 = 2
PTR_64_OFFSET = 3
ARM64E = 6
ARM64E_USERLAND = 7
ARM64E_FIRMWARE = 8
ARM64E_USERLAND24 = 12
PTR_32 = 1
PTR_32_CACHE = 4
PTR_32_FIRMWARE = 5

FORMATS = {
    PTR_64: 'ptr64', PTR_64_OFFSET: 'ptr64_offset', ARM64E: 'arm64e',
    ARM64E_USERLAND: 'arm64e_userland', ARM64E_FIRMWARE: 'arm64e_firmware',
    ARM64E_USERLAND24: 'arm64e_userland24',
}


class Cache(object):
    def __init__(self, subfile):
        self.dir = os.path.dirname(os.path.abspath(subfile))
        self.files = {}
        self.maps = []
        for name in os.listdir(self.dir):
            if not name.startswith('dyld_shared_cache_arm64e'):
                continue
            path = os.path.join(self.dir, name)
            if not os.path.isfile(path):
                continue
            f = open(path, 'rb')
            head = f.read(0x40)
            if head[:7] != b'dyld_v1':
                f.close()
                continue
            moff = struct.unpack_from('<I', head, 0x10)[0]
            mcnt = struct.unpack_from('<I', head, 0x14)[0]
            self.files[name] = (f, head)
            if not moff or not mcnt or mcnt > 64:
                continue
            f.seek(moff)
            raw = f.read(mcnt * 32)
            for i in range(mcnt):
                addr, size, foff, maxprot, initprot = struct.unpack_from(
                    '<QQQII', raw, i * 32)
                if size:
                    self.maps.append((addr, size, foff, initprot, name))
        self.maps.sort()

    def locate(self, va):
        for addr, size, foff, initprot, name in self.maps:
            if addr <= va < addr + size:
                return (name, foff + (va - addr))
        return None

    def read(self, va, n):
        hit = self.locate(va)
        if not hit:
            return None
        name, off = hit
        f = self.files[name][0]
        f.seek(off)
        return f.read(n)

    def u64(self, va):
        b = self.read(va, 8)
        return struct.unpack('<Q', b)[0] if b else None


def image_of(cache, va):
    """Find the Mach-O image whose __TEXT covers va by scanning its subcache."""
    hit = cache.locate(va)
    if not hit:
        return None
    name = hit[0]
    f = cache.files[name][0]
    total = os.fstat(f.fileno()).st_size
    best = None
    offset = 0
    needle = b'\xcf\xfa\xed\xfe'
    while True:
        f.seek(offset)
        chunk = f.read(min(1 << 22, total - offset))
        if not chunk:
            break
        i = chunk.find(needle)
        while i >= 0:
            pos = offset + i
            if pos % 4 == 0:
                img = try_image(f, pos, va)
                if img:
                    best = img
            i = chunk.find(needle, i + 1)
        offset += len(chunk) - 4
        if offset >= total:
            break
    return best


def try_image(f, pos, va):
    f.seek(pos)
    head = f.read(32)
    if len(head) < 32:
        return None
    magic, cputype, cpusub, filetype, ncmds, sizeofcmds, flags, res = \
        struct.unpack('<IiiIIIII', head)
    if cputype != 0x0100000C or ncmds > 400:
        return None
    f.seek(pos + 32)
    cmds = f.read(sizeofcmds)
    off = 0
    text = None
    segs = []
    fixups = None
    path = None
    for _ in range(ncmds):
        if off + 8 > len(cmds):
            return None
        cmd, size = struct.unpack_from('<II', cmds, off)
        if size < 8:
            return None
        if cmd == 0x19:
            segname = cmds[off + 8:off + 24].rstrip(b'\0').decode('latin1')
            vmaddr, vmsize, fileoff, filesize = struct.unpack_from(
                '<QQQQ', cmds, off + 24)
            segs.append((segname, vmaddr, vmsize, fileoff))
            if segname == '__TEXT':
                text = (vmaddr, vmsize, fileoff)
        elif cmd == 0x80000034:
            dataoff, datasize = struct.unpack_from('<II', cmds, off + 8)
            fixups = (dataoff, datasize)
        elif cmd in (0xD, 0x1F):
            nameoff = struct.unpack_from('<I', cmds, off + 8)[0]
            s = off + nameoff
            e = cmds.find(b'\0', s, s + 400)
            path = cmds[s:e].decode('latin1')
        off += size
    if not text or not fixups:
        return None
    vmaddr, vmsize, fileoff = text
    if not (vmaddr <= va < vmaddr + vmsize):
        return None
    return {'pos': pos, 'path': path, 'vmaddr': vmaddr, 'segs': segs,
            'fixups': fixups, 'file': f}


def linkedit_bytes(cache, off, size):
    """Fixup payload lives in __LINKEDIT, which is its own subcache file."""
    for name in cache.files:
        if 'dyldlinkedit' in name:
            f = cache.files[name][0]
            if os.fstat(f.fileno()).st_size >= off + size:
                f.seek(off)
                return f.read(size)
    hit = cache.locate(0)
    for name, (f, head) in cache.files.items():
        if os.fstat(f.fileno()).st_size >= off + size:
            f.seek(off)
            return f.read(size)
    return None


def decode_imports(payload):
    version, starts, imports, symbols, count, ifmt, sfmt = struct.unpack_from(
        '<7I', payload, 0)
    out = []
    for i in range(count):
        if ifmt == 1:
            lib, weak, nameoff = struct.unpack_from('<I', payload, imports + i * 4)[0], 0, 0
            word = struct.unpack_from('<I', payload, imports + i * 4)[0]
            lib = word & 0xff
            weak = (word >> 8) & 1
            nameoff = word >> 9
            out.append((lib, weak, nameoff))
        elif ifmt in (2, 3):
            base = imports + i * (4 if ifmt == 2 else 8)
            word = struct.unpack_from('<I', payload, base)[0]
            lib = word & 0xff
            weak = (word >> 8) & 1
            nameoff = word >> 9
            out.append((lib, weak, nameoff))
    return version, starts, imports, symbols, count, ifmt, sfmt, out


def name_at(payload, symoff, off):
    start = symoff + off
    end = payload.find(b'\0', start, start + 512)
    if end < 0:
        return None
    return payload[start:end].decode('latin1')


def walk_slot(cache, img, slot):
    payload_off, payload_size = img['fixups']
    payload = linkedit_bytes(cache, payload_off, payload_size)
    if not payload:
        return 'fixup payload unreadable'
    version, starts, imports, symbols, count, ifmt, sfmt, imps = \
        decode_imports(payload)
    report = ['payload version %d, %d imports (format %d)' % (version, count, ifmt)]

    # starts_in_image: header then a start record per segment
    nseg = struct.unpack_from('<I', payload, starts)[0]
    pos = starts + 4
    seg_recs = []
    for _ in range(nseg):
        seg_off, max_valid, page_count, pad = struct.unpack_from('<IIHH', payload, pos)
        seg_recs.append((seg_off, max_valid, page_count, pos))
        pos += 12 + page_count * 2
    report.append('starts: %d segments' % nseg)

    for seg_off, max_valid, page_count, rec_pos in seg_recs:
        # find the segment this record describes
        seg = None
        for segname, vmaddr, vmsize, fileoff in img['segs']:
            if vmaddr - img['vmaddr'] == seg_off:
                seg = (segname, vmaddr, vmsize)
                break
        if not seg:
            continue
        segname, seg_vm, seg_size = seg
        if not (seg_vm <= slot < seg_vm + seg_size):
            continue
        head_off = rec_pos + 12 + page_count * 2
        size, page_size, ptr_fmt, seg_file_off, maxv, pcount = struct.unpack_from(
            '<IHHQIH', payload, head_off)
        pages = struct.unpack_from('<%dH' % pcount, payload, head_off + 22)
        report.append('segment %s slot inside, pointer format %s, %d pages'
                      % (segname, FORMATS.get(ptr_fmt, ptr_fmt), pcount))
        page_index = (slot - seg_vm) // 0x4000
        chain = None
        for i, entry in enumerate(pages):
            if entry & 0x7FFF:
                first = seg_vm + (i * 0x4000) + (entry & 0x7FFF) * 4
                if first <= slot and (first - seg_vm) // 0x4000 <= page_index:
                    chain = first
        if chain is None:
            report.append('no chain start at or before slot')
            return '\n'.join(report)
        seen = set()
        va = chain
        while va is not None and va not in seen:
            seen.add(va)
            raw = cache.u64(va)
            if raw is None:
                break
            is_bind = (raw >> 62) & 1
            is_auth = (raw >> 63) & 1
            if ptr_fmt in (PTR_64, PTR_64_OFFSET):
                nxt = (raw >> 51) & 0xfff
                ordinal = raw & 0xffffff
            elif ptr_fmt in (ARM64E, ARM64E_USERLAND, ARM64E_USERLAND24, ARM64E_FIRMWARE):
                nxt = (raw >> 51) & 0x7ff
                ordinal = raw & 0xffffff if ptr_fmt == ARM64E_USERLAND24 else raw & 0xffff
            else:
                break
            if va == slot:
                report.append('slot %#x raw %#018x bind=%d auth=%d ordinal=%#x'
                              % (va, raw, is_bind, is_auth, ordinal))
                if is_bind and ordinal < len(imps):
                    lib, weak, nameoff = imps[ordinal]
                    report.append('  -> lib %d weak %d %s'
                                  % (lib, weak, name_at(payload, symbols, nameoff)))
                elif is_bind:
                    report.append('  ordinal out of range (%d imports)' % len(imps))
                else:
                    target = raw & ((1 << 51) - 1)
                    report.append('  -> rebase target %#x' % target)
                return '\n'.join(report)
            step = nxt * 4 if nxt else 0
            va = va + step if step else None
        report.append('slot not reached by chain')
        return '\n'.join(report)
    return '\n'.join(report + ['slot not in a chained segment'])


def main():
    subfile = sys.argv[1]
    cache = Cache(subfile)
    for arg in sys.argv[2:]:
        slot = int(arg, 16)
        print('=== slot %#x' % slot)
        img = image_of(cache, slot)
        if not img:
            print('  owning image not found')
            continue
        print('  image %s (file %#x, text %#x)'
              % (img['path'], img['pos'], img['vmaddr']))
        print(walk_slot(cache, img, slot))
    return 0


if __name__ == '__main__':
    sys.exit(main())
