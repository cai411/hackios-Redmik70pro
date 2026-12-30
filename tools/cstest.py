import sys

from capstone import CS_ARCH_ARM64, CS_MODE_ARM, Cs

p = sys.argv[1]
d = open(p, 'rb').read()
print('file', len(d))
print('first16', d[:16].hex())
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
code = d[0:0x100]
n = 0
for x in md.disasm(code, 0x100000000):
    n += 1
    if n <= 8:
        print(hex(x.address), x.mnemonic, x.op_str)
print('count', n)
