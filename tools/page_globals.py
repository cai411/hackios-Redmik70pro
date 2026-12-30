"""List every global access on one adrp page.

usage: page_globals.py FILE 0x100086000 [--ctx N]
"""

import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

import stubnames

path = sys.argv[1]
pageaddr = int(sys.argv[2], 16)
ctx = 4
if '--ctx' in sys.argv:
    ctx = int(sys.argv[sys.argv.index('--ctx') + 1])

data, segs, secs, fix = stubnames.load(path)
text_va = text_size = None
for name, va, size in secs:
    if name == '__text':
        text_va, text_size = va, size
text = data[stubnames.va_to_off(segs, text_va):][:text_size]

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
insns = list(md.disasm(text, text_va))
seen = {}
for i, ins in enumerate(insns):
    if ins.mnemonic != 'adrp':
        continue
    parts = ins.op_str.split(', ')
    try:
        page = int(parts[1].lstrip('#'), 0)
    except (IndexError, ValueError):
        continue
    if page != pageaddr:
        continue
    for j in range(i + 1, min(i + 10, len(insns))):
        n = insns[j]
        if n.mnemonic in ('add', 'ldr', 'str', 'ldrb', 'strb', 'ldrsw', 'ldrsb', 'strh', 'ldrh', 'ldur', 'stur'):
            if '#' not in n.op_str:
                continue
            offs = n.op_str.split('#')[-1].rstrip(']')
            try:
                offv = int(offs, 0)
            except ValueError:
                continue
            key = offv
            seen.setdefault(key, []).append((i, j))
            break
for off in sorted(seen):
    spot = seen[off][0]
    print('== +0x%x  (0x%x)  %d site(s)' % (off, pageaddr + off, len(seen[off])))
    lo = max(0, spot[0] - ctx)
    hi = min(len(insns), spot[1] + 3)
    for k in range(lo, hi):
        mark = '>>' if k in spot else '  '
        print('%s 0x%x  %-8s %s' % (mark, insns[k].address, insns[k].mnemonic, insns[k].op_str))
