"""Make an edited arm64e Mach-O a platform binary again, the port's way.

The kernel's AMFI stand-in (hk/kernel/overlay/bsd/kern/kern_minimac.c:63) marks a
process a platform binary when the CodeDirectory carries CS_ADHOC:

    if (*cs_flags & CS_ADHOC) { *cs_flags |= CS_PLATFORM_BINARY; }

and launchd refuses to run a boot task that is not one ("boot task is not a
platform binary").  A CodeDirectory whose page hashes no longer match the code
also loses CS_VALID (CODE SIGNING: cs_invalid_page), so an edited binary needs
both: the page hashes made again and CS_ADHOC set.  ldid -Cadhoc does exactly
this on a host with ldid; here the same two steps are done in place, for the
CodeDirectories that are already in the signature (SHA1, SHA256, ...), leaving
the special slots, the entitlements and the requirements alone.

usage: resign_adhoc.py FILE...          (in place, prints what it changed)
       resign_adhoc.py -q FILE...       (only the one-line result per file)
"""

import hashlib
import struct
import sys

MH_MAGIC_64 = 0xFEEDFACF
LC_CODE_SIGNATURE = 0x1D

CS_ADHOC = 0x2
CS_SIGNED = 0x1

CSMAGIC_EMBEDDED_SIGNATURE = 0xFADE0CC0
CSMAGIC_CODEDIRECTORY = 0xFADE0C02
CSSLOT_CODEDIRECTORY = 0x0
CSSLOT_ALTERNATE_CODEDIRECTORIES = 0x1000

HASH_BY_NAME = {1: 'sha1', 2: 'sha256', 3: 'sha256-truncated', 4: 'sha384'}


def rd32(b, o):
    return struct.unpack_from('>I', b, o)[0]


def wr32(b, o, v):
    struct.pack_into('>I', b, o, v)


def rd64(b, o):
    return struct.unpack_from('<Q', b, o)[0]


def pages_hashed(data, cd, hash_code):
    """Recompute one CodeDirectory's code slots over the file's code pages."""
    page_log = cd[0x27]
    if page_log == 0:
        raise SystemExit('CodeDirectory has no page size: not page hashed')
    page = 1 << page_log
    limit = rd32(cd, 0x20)
    slots = rd32(cd, 0x1C)
    hashoff = rd32(cd, 0x10)
    size = cd[0x24]
    htype = cd[0x25]
    h = HASH_BY_NAME.get(htype)
    if h is None:
        raise SystemExit('hash type %d unknown' % htype)
    changed = 0
    for i in range(slots):
        start = i * page
        if start >= limit:
            break
        chunk = data[start:min(start + page, limit)]
        new = hash_code(chunk).digest()[:size]
        at = hashoff + i * size
        if bytes(cd[at:at + size]) != new:
            cd[at:at + size] = new
            changed += 1
    return changed, slots, h


def cdhash(cd, size):
    htype = cd[0x25]
    h = HASH_BY_NAME.get(htype, 'sha256')
    return hashlib.new(h, bytes(cd)).digest()[:20]


def uuid_of(b):
    return '%02X%02X%02X%02X-%02X%02X-%02X%02X-%02X%02X-%02X%02X%02X%02X%02X%02X' % tuple(b[:16])


def process(path, quiet):
    data = bytearray(open(path, 'rb').read())
    if len(data) < 32 or struct.unpack_from('<I', data, 0)[0] != MH_MAGIC_64:
        raise SystemExit('%s: not a 64-bit Mach-O' % path)
    ncmds = struct.unpack_from('<I', data, 16)[0]
    off = 32
    sig = None
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from('<II', data, off)
        if cmd == LC_CODE_SIGNATURE:
            sig = (struct.unpack_from('<I', data, off + 8)[0],
                   struct.unpack_from('<I', data, off + 12)[0])
        off += cmdsize
    if sig is None:
        raise SystemExit('%s: no LC_CODE_SIGNATURE' % path)
    sigoff, sigsize = sig
    blob = data[sigoff:sigoff + sigsize]
    if rd32(blob, 0) != CSMAGIC_EMBEDDED_SIGNATURE:
        raise SystemExit('%s: no embedded signature' % path)
    count = rd32(blob, 8)
    entries = []
    for i in range(count):
        etype = rd32(blob, 12 + i * 8)
        eoff = rd32(blob, 16 + i * 8)
        entries.append((etype, eoff))

    touched = []
    for etype, eoff in entries:
        if etype != CSSLOT_CODEDIRECTORY and etype < CSSLOT_ALTERNATE_CODEDIRECTORIES:
            continue
        if rd32(blob, eoff) != CSMAGIC_CODEDIRECTORY:
            continue
        cd = bytearray(blob[eoff:])
        # the CD's length is not stored; its slots end where the next blob starts
        flags = rd32(cd, 0x0C)
        before_hash = uuid_of(cdhash(cd, cd[0x24]))
        htype = cd[0x25]
        changed, slots, hname = pages_hashed(data, cd, lambda c, t=htype: hashlib.new(HASH_BY_NAME[t], c))
        newflags = flags | CS_ADHOC | CS_SIGNED
        wr32(cd, 0x0C, newflags)
        blob[eoff:eoff + len(cd)] = cd
        after_hash = uuid_of(cdhash(cd, cd[0x24]))
        touched.append((etype, hname, slots, changed, flags, newflags, before_hash, after_hash))

    if not touched:
        raise SystemExit('%s: no CodeDirectory found' % path)
    data[sigoff:sigoff + sigsize] = blob
    open(path, 'wb').write(data)
    if quiet:
        print('%s: %d CD(s), %s' % (path, len(touched),
                                    ', '.join('slots %d of %d redone' % (c, n) for _, _, n, c, *_ in touched)))
        return
    print(path)
    for etype, hname, slots, changed, flags, newflags, bh, ah in touched:
        print('  slot 0x%x %-6s code slots %d, %d whose hash changed' % (etype, hname, slots, changed))
        print('    flags %#x -> %#x (CS_ADHOC|CS_SIGNED)' % (flags, newflags))
        print('    cdhash %s -> %s' % (bh, ah))


def main(argv):
    quiet = '-q' in argv
    files = [a for a in argv[1:] if a != '-q']
    if not files:
        raise SystemExit(__doc__)
    for f in files:
        process(f, quiet)


if __name__ == '__main__':
    main(sys.argv)
