"""Scan a Mach-O's __TEXT word by word and report branches and string refs.

capstone's linear sweep stops at the first undecodable word (the Mach-O
header), so decoding is done at a fixed 4-byte stride instead.

usage: wordscan.py MACHO --targets 0xADDR[,0xADDR] | --strings PATH
"""

import struct
import sys

from capstone import CS_ARCH_ARM64, CS_MODE_ARM, Cs

path = sys.argv[1]
mode = sys.argv[2]
arg = sys.argv[3]

d = open(path, 'rb').read()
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
text = d[fo:fo + size_text]

if mode == '--targets':
    wanted = {int(t, 16) for t in arg.split(',')}
    for off in range(0, len(text) - 4, 4):
        for x in md.disasm(text[off:off + 4], va + off):
            if x.mnemonic in ('bl', 'b') and x.op_str.startswith('#'):
                try:
                    t = int(x.op_str.split('#')[1], 16)
                except ValueError:
                    continue
                if t in wanted:
                    print('call', x.mnemonic, hex(x.address), '->', hex(t))
            break
elif mode == '--strings':
    wanted_addr = set()
    hay = d
    start = 0
    while True:
        i = hay.find(arg.encode(), start)
        if i < 0:
            break
        wanted_addr.add(va + i)
        start = i + 1
    print('string at', [hex(a) for a in wanted_addr])
    prev = None
    for off in range(0, len(text) - 4, 4):
        addr = va + off
        cur = None
        for x in md.disasm(text[off:off + 4], addr):
            cur = x
            break
        if cur is None:
            prev = None
            continue
        if cur.mnemonic == 'adrp':
            try:
                prev = (addr, int(cur.op_str.split('#')[1], 16), cur.op_str.split(',')[0])
            except (IndexError, ValueError):
                prev = None
            continue
        if prev and cur.mnemonic in ('add', 'ldr', 'ldrsw', 'ldrb') and '#' in cur.op_str:
            try:
                imm = int(cur.op_str.rsplit('#', 1)[1], 16)
            except ValueError:
                prev = None
                continue
            if prev[1] + imm in wanted_addr:
                print('ref at', hex(prev[0]), '->', hex(prev[1] + imm))
            prev = None
else:
    sys.exit('usage: wordscan.py MACHO --targets LIST | --strings TEXT')
