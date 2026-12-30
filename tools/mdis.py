import struct
import sys

from capstone import CS_ARCH_ARM64, CS_MODE_ARM, Cs

path, lo_s, hi_s = sys.argv[1], sys.argv[2], sys.argv[3]
d = open(path, 'rb').read()
ncmds = struct.unpack_from('<I', d, 16)[0]
o = 32
seg = None
for _ in range(ncmds):
    cmd, size = struct.unpack_from('<II', d, o)
    if cmd == 0x19 and d[o + 8:o + 24].rstrip(b'\0') == b'__TEXT':
        seg = (struct.unpack_from('<Q', d, o + 24)[0], struct.unpack_from('<Q', d, o + 40)[0])
    o += size
va, fo = seg
lo, hi = int(lo_s, 16), int(hi_s, 16)
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
for x in md.disasm(d[fo + lo - va:fo + hi - va], lo):
    print(hex(x.address), x.mnemonic, x.op_str)
