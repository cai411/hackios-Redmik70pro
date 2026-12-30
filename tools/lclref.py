"""Disassemble launchd_cache_loader and show the code around the interesting strings.

usage: lclref.py PATH
"""

import struct
import sys

from capstone import CS_ARCH_ARM64, CS_MODE_ARM, Cs

path = sys.argv[1]
d = open(path, 'rb').read()
VA = 0x100000000
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
ins = list(md.disasm(d, VA))

targets = {
    0x1d02: 'abort:',
    0x2003: 'Unable to find AMFI',
    0x2017: 'Unable to connect to AMFI',
    0x1d30: 'Using default cache paths',
    0x1e00: 'Failed to push signature',
    0x2017: 'Unable to connect to AMFI',
    0x2048: 'cdhash: %s is not in trust cache',
}
addrs = {VA + t: v for t, v in targets.items()}

for i, x in enumerate(ins):
    if x.mnemonic == 'adrp' and i + 1 < len(ins) and ins[i + 1].mnemonic == 'add':
        try:
            base = int(x.op_str.split('#')[1], 16)
            off = int(ins[i + 1].op_str.split('#')[1], 16)
        except (IndexError, ValueError):
            continue
        tgt = base + off
        if tgt in addrs:
            print('REF', addrs[tgt], 'at', hex(x.address))
            for y in ins[max(0, i - 16):i + 20]:
                print('    ', hex(y.address), y.mnemonic, y.op_str)
            print()
