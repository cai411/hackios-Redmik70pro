"""List call sites of an address inside a Mach-O's __TEXT.

usage: callers.py MACHO TARGET_HEX
"""

import struct
import sys

from capstone import CS_ARCH_ARM64, CS_MODE_ARM, Cs

path = sys.argv[1]
target = int(sys.argv[2], 16)

d = open(path, 'rb').read()
ncmds = struct.unpack_from('<I', d, 16)[0]
o = 32
for _ in range(ncmds):
    cmd, size = struct.unpack_from('<II', d, o)
    if cmd == 0x19 and d[o + 8:o + 24].rstrip(b'\0') == b'__TEXT':
        va = struct.unpack_from('<Q', d, o + 24)[0]
        size_text = struct.unpack_from('<Q', d, o + 32)[0]
        fo = struct.unpack_from('<Q', d, o + 40)[0]
    o += size

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.skipdata = True
ins = list(md.disasm(d[fo:fo + size_text], va))
print('insns', len(ins))
for i, x in enumerate(ins):
    if x.mnemonic in ('bl', 'b') and x.op_str.startswith('#'):
        try:
            t = int(x.op_str.split('#')[1], 16)
        except ValueError:
            continue
        if t == target:
            print(x.mnemonic, 'at', hex(x.address), '->', hex(t))
            for y in ins[max(0, i - 12):i + 8]:
                print('    ', hex(y.address), y.mnemonic, y.op_str)
            print()
