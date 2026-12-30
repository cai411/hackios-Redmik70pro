"""Look at the load commands and find code that references the 'abort' string."""

import struct
import sys

from capstone import CS_ARCH_ARM64, CS_MODE_ARM, Cs

path = sys.argv[1]
d = open(path, 'rb').read()
ncmds = struct.unpack_from('<I', d, 16)[0]
o = 32
segs = {}
text = None
for _ in range(ncmds):
    cmd, size = struct.unpack_from('<II', d, o)
    if cmd == 0x19:
        name = d[o + 8:o + 24].rstrip(b'\0').decode()
        va, vs = struct.unpack_from('<QQ', d, o + 24)
        fo, fs = struct.unpack_from('<QQ', d, o + 40)
        segs[name] = (va, vs, fo, fs)
    o += size
for k, v in segs.items():
    print(k, 'va', hex(v[0]), 'vsize', hex(v[1]), 'file', hex(v[2]), hex(v[3]))
    if k == '__TEXT':
        text = v

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
va, vs, fo, fs = text
code = d[fo:fo + fs]
ins = list(md.disasm(code, va))
print('text insns', len(ins))
for x in ins:
    if 'abort' in x.op_str or '0x1d' in x.op_str:
        print(hex(x.address), x.mnemonic, x.op_str)
print('--- adrp sample ---')
for x in ins[:12]:
    print(hex(x.address), x.mnemonic, x.op_str)
