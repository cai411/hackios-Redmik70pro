import struct
import sys

from capstone import CS_ARCH_ARM64, CS_MODE_ARM, Cs
from capstone.arm64 import ARM64_OP_IMM, ARM64_OP_MEM, ARM64_OP_REG

PATH = sys.argv[1]
NEEDLES = sys.argv[2:]
if not NEEDLES:
    raise SystemExit('usage: xref_strings.py FILE STRING [STRING...]')


def load(p):
    data = open(p, 'rb').read()
    magic, cputype, cpusub, filetype, ncmds, sizeofcmds = struct.unpack_from('<IiiIII', data, 0)
    assert magic == 0xfeedfacf, hex(magic)
    off = 32
    segs = []
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from('<II', data, off)
        if cmd == 0x19:
            name = data[off + 8:off + 24].rstrip(b'\0').decode()
            vmaddr, vmsize, fileoff, filesize = struct.unpack_from('<QQQQ', data, off + 24)
            segs.append((name, vmaddr, vmsize, fileoff, filesize))
        off += cmdsize
    return data, segs


data, segs = load(PATH)


def va_of(fileoff):
    for name, vmaddr, vmsize, off, size in segs:
        if off <= fileoff < off + max(size, 1):
            return vmaddr + (fileoff - off)
    return None


text = [s for s in segs if s[0] == '__TEXT'][0]
text_va, text_off, text_size = text[1], text[3], text[4]
code = data[text_off:text_off + text_size]

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.detail = True
md.skipdata = True
insns = list(md.disasm(code, text_va))
print('decoded %d insns (text va 0x%x size 0x%x)' % (len(insns), text_va, text_size))
by_addr = {i.address: n for n, i in enumerate(insns)}

for needle in NEEDLES:
    idx = data.find(needle.encode() + b'\0')
    if idx < 0:
        print('missing string:', needle)
        continue
    tva = va_of(idx)
    print('==== %r va 0x%x' % (needle, tva))
    hits = []
    for n in range(len(insns) - 1):
        a, b = insns[n], insns[n + 1]
        if a.mnemonic != 'adrp' or a.operands[1].type != ARM64_OP_IMM:
            continue
        page, reg = a.operands[1].imm, a.operands[0].reg
        if b.id == 0:
            continue
        if len(b.operands) and b.operands[0].type == ARM64_OP_REG and b.operands[0].reg == reg:
            if b.mnemonic == 'add' and len(b.operands) > 2 and b.operands[2].type == ARM64_OP_IMM:
                if page + b.operands[2].imm == tva:
                    hits.append(a.address)
            elif b.mnemonic == 'ldr' and b.operands[1].type == ARM64_OP_MEM:
                mem = b.operands[1].mem
                if mem.base == reg and page + mem.disp == tva:
                    hits.append(a.address)
    if not hits:
        print('  no xref')
        continue
    for h in hits:
        print('  xref at 0x%x' % h)
        n = by_addr[h]
        lo = max(0, n - 14)
        for k in range(lo, min(len(insns), n + 10)):
            mark = '>>' if h <= insns[k].address < h + 8 else '  '
            print('   %s 0x%x  %-8s %s' % (mark, insns[k].address, insns[k].mnemonic, insns[k].op_str))
        print('   ----')
