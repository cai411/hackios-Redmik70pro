import struct
import sys

from capstone import CS_ARCH_ARM64, CS_MODE_ARM, Cs

PATH = sys.argv[1]
TARGETS = [int(a, 16) for a in sys.argv[2:]]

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

text = [s for s in segs if s[0] == '__TEXT'][0]
text_va, text_off, text_size = text[1], text[3], text[4]
code = data[text_off:text_off + text_size]

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.detail = False
md.skipdata = True
insns = list(md.disasm(code, text_va))
print('decoded %d insns' % len(insns))

for t in TARGETS:
    print('==== callers of 0x%x' % t)
    hits = []
    for n, i in enumerate(insns):
        if i.mnemonic in ('bl', 'b') and i.op_str == '#0x%x' % t:
            hits.append(n)
        elif i.mnemonic in ('adrp',) and i.op_str.endswith('#0x%x' % (t & ~0xfff)):
            if n + 1 < len(insns):
                b = insns[n + 1]
                if b.mnemonic == 'add' and b.op_str.endswith('#0x%x' % (t & 0xfff)):
                    hits.append(n)
    if not hits:
        print('  none')
    for n in hits:
        print('  at 0x%x  (%s)' % (insns[n].address, insns[n].mnemonic))
        lo = max(0, n - 18)
        for k in range(lo, min(len(insns), n + 6)):
            mark = '>>' if k >= n else '  '
            print('   %s 0x%x  %-8s %s' % (mark, insns[k].address, insns[k].mnemonic, insns[k].op_str))
        print('   ----')
