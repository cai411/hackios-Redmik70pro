"""Replace the calls to an address with nops inside a Mach-O.

usage: nopcall.py MACHO TARGET_HEX
"""

import struct
import sys

from capstone import CS_ARCH_ARM64, CS_MODE_ARM, Cs

path = sys.argv[1]
target = int(sys.argv[2], 16)

d = bytearray(open(path, 'rb').read())
ncmds = struct.unpack_from('<I', d, 16)[0]
o = 32
va = size_text = fo = None
for _ in range(ncmds):
    cmd, size = struct.unpack_from('<II', d, o)
    if cmd == 0x19 and d[o + 8:o + 24].rstrip(b'\0') == b'__TEXT':
        va = struct.unpack_from('<Q', d, o + 24)[0]
        size_text = struct.unpack_from('<Q', d, o + 32)[0]
        fo = struct.unpack_from('<Q', d, o + 40)[0]
    o += size

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.skipdata = True
ins = list(md.disasm(bytes(d[fo:fo + size_text]), va))
patched = 0
for x in ins:
    if x.mnemonic == 'bl' and x.op_str.startswith('#'):
        try:
            t = int(x.op_str.split('#')[1], 16)
        except ValueError:
            continue
        if t != target:
            continue
        off = fo + (x.address - va)
        old = struct.unpack_from('<I', d, off)[0]
        struct.pack_into('<I', d, off, 0xD503201F)
        print('nopcall: 0x%x (file 0x%x) %08x -> d503201f' % (x.address, off, old))
        patched += 1
if not patched:
    sys.exit('nopcall: no call to 0x%x' % target)
open(path, 'wb').write(bytes(d))
print('nopcall: %d call(s) nop-ed in %s' % (patched, path))
