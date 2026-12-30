import struct
import sys

from capstone import CS_ARCH_ARM64, CS_MODE_ARM, Cs

PATH = sys.argv[1]
START = int(sys.argv[2], 16)
END = int(sys.argv[3], 16)

data = open(PATH, 'rb').read()
magic, cputype, cpusub, filetype, ncmds, sizeofcmds = struct.unpack_from('<IiiIII', data, 0)
off = 32
segs = []
for _ in range(ncmds):
    cmd, cmdsize = struct.unpack_from('<II', data, off)
    if cmd == 0x19:
        name = data[off + 8:off + 24].rstrip(b'\0').decode()
        vmaddr, vmsize, fileoff, filesize = struct.unpack_from('<QQQQ', data, off + 24)
        segs.append((name, vmaddr, vmsize, fileoff, filesize))
    off += cmdsize

blob = None
for name, vmaddr, vmsize, fileoff, filesize in segs:
    if vmaddr <= START < vmaddr + max(filesize, vmsize):
        blob = data[fileoff + (START - vmaddr):fileoff + (END - vmaddr)]
        break
if blob is None:
    raise SystemExit('address not mapped')

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.detail = False
md.skipdata = True
for i in md.disasm(blob, START):
    note = ''
    if i.mnemonic in ('bl', 'b') and i.op_str.startswith('#'):
        note = ''
    print('0x%x  %-8s %s' % (i.address, i.mnemonic, i.op_str))
