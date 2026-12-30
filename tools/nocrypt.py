# Clear the cryptsize field of LC_ENCRYPTION_INFO_64.
#
# The kernel's set_code_unprotect() bails out early only when cryptsize is zero.
# lld gives our static binaries cryptid 0 but cryptsize 0x4000, which sends the
# kernel into text_crypter_create() -> it fails -> load_machfile returns
# LOAD_RESOURCE (4) -> exec fails with SIGKILL namespace 9 code 1.
#
#   python tools\nocrypt.py FILE [...]

import struct
import sys

LC_ENCRYPTION_INFO_64 = 0x2C
MH_MAGIC_64 = 0xFEEDFACF

for path in sys.argv[1:]:
    with open(path, 'rb') as f:
        data = bytearray(f.read())

    magic, cputype, cpusubtype, filetype, ncmds, sizeofcmds, flags, _ = \
        struct.unpack_from('<IiiIIIII', data, 0)
    if magic != MH_MAGIC_64:
        print('%s: not a 64-bit Mach-O' % path)
        continue

    off = 32
    hit = False
    for _ in range(ncmds):
        cmd, size = struct.unpack_from('<II', data, off)
        if cmd == LC_ENCRYPTION_INFO_64:
            cryptoff, cryptsize, cryptid, pad = struct.unpack_from('<IIII', data, off + 8)
            print('%s: cryptoff 0x%x cryptsize 0x%x cryptid %d -> cryptsize 0'
                  % (path, cryptoff, cryptsize, cryptid))
            struct.pack_into('<I', data, off + 12, 0)
            hit = True
        off += size

    if not hit:
        print('%s: no LC_ENCRYPTION_INFO_64 (nothing to do)' % path)
        continue

    with open(path, 'wb') as f:
        f.write(data)
