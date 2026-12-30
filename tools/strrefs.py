"""Find a string in a Mach-O and show the code that references it.

usage: strrefs.py MACHO SUBSTRING [CONTEXT]
"""

import struct
import sys

from capstone import CS_ARCH_ARM64, CS_MODE_ARM, Cs

path = sys.argv[1]
needle = sys.argv[2].encode()
ctx = int(sys.argv[3]) if len(sys.argv) > 3 else 12

d = open(path, 'rb').read()
ncmds = struct.unpack_from('<I', d, 16)[0]
o = 32
va_text = size_text = fo_text = None
for _ in range(ncmds):
    cmd, size = struct.unpack_from('<II', d, o)
    if cmd == 0x19 and d[o + 8:o + 24].rstrip(b'\0') == b'__TEXT':
        va_text = struct.unpack_from('<Q', d, o + 24)[0]
        size_text = struct.unpack_from('<Q', d, o + 32)[0]
        fo_text = struct.unpack_from('<Q', d, o + 40)[0]
    o += size

hits = []
start = 0
while True:
    i = d.find(needle, start)
    if i < 0:
        break
    hits.append(i)
    start = i + 1
print('string hits', [hex(h) for h in hits])
if not hits:
    sys.exit(0)

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.skipdata = True
code = d[fo_text:fo_text + size_text]
ins = list(md.disasm(code, va_text))
print('insns in __TEXT', len(ins))

targets = {va_text + h for h in hits}
refs = []
for i, x in enumerate(ins):
    if x.mnemonic != 'adrp':
        continue
    try:
        base = int(x.op_str.split('#')[1], 16)
    except (IndexError, ValueError):
        continue
    for j in (i + 1, i + 2, i + 3):
        if j >= len(ins):
            break
        y = ins[j]
        if y.mnemonic not in ('add', 'ldr', 'ldrsw', 'ldrb') or '#' not in y.op_str:
            continue
        try:
            off = int(y.op_str.rsplit('#', 1)[1], 16)
        except ValueError:
            continue
        if base + off in targets:
            refs.append(i)
            break
print('refs', [hex(ins[i].address) for i in refs])
for i in refs:
    print('--- ref at', hex(ins[i].address), '---')
    for y in ins[max(0, i - ctx):i + ctx]:
        print('    ', hex(y.address), y.mnemonic, y.op_str)
