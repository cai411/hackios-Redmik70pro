"""Find code that reads or writes one global (adrp page + ldr/str offset).

usage: xref_global.py FILE 0x100086a70 [--ctx N] [--max N]
"""

import struct
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

import stubnames

path = sys.argv[1]
target = int(sys.argv[2], 16)
ctx = 6
maxhits = 40
if '--ctx' in sys.argv:
    ctx = int(sys.argv[sys.argv.index('--ctx') + 1])
if '--max' in sys.argv:
    maxhits = int(sys.argv[sys.argv.index('--max') + 1])

data, segs, secs, fix = stubnames.load(path)
text_va = text_size = None
for name, va, size in secs:
    if name == '__text':
        text_va, text_size = va, size
text_off = stubnames.va_to_off(segs, text_va)
text = data[text_off:text_off + text_size]

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
insns = list(md.disasm(text, text_va))
adrp_page = {}
hits = 0
for i, ins in enumerate(insns):
    if ins.mnemonic == 'adrp':
        parts = ins.op_str.split(', ')
        try:
            adrp_page[i] = int(parts[1].lstrip('#'), 0)
        except (IndexError, ValueError):
            pass
        continue
    if ins.mnemonic not in ('ldr', 'str', 'ldrb', 'strb', 'ldrsw', 'ldrsb', 'strh', 'ldrh'):
        continue
    if ']' not in ins.op_str:
        continue
    mem = ins.op_str.split(', ')[1] if ', ' in ins.op_str else ''
    if '#' not in mem:
        continue
    offs = mem.split('#')[-1].rstrip(']')
    try:
        offv = int(offs, 0)
    except ValueError:
        continue
    for j in range(max(0, i - 4), i):
        if j in adrp_page and (adrp_page[j] + offv) == target:
            lo = max(0, j - ctx)
            hi = min(len(insns), i + 3)
            print('--- %s to 0x%x at 0x%x (adrp 0x%x)' % (ins.mnemonic, target, ins.address, insns[j].address))
            for k in range(lo, hi):
                mark = '>>' if k in (j, i) else '  '
                print('%s 0x%x  %-8s %s' % (mark, insns[k].address, insns[k].mnemonic, insns[k].op_str))
            hits += 1
            if hits >= maxhits:
                sys.exit(0)
            break
print('# %d hit(s)' % hits)
