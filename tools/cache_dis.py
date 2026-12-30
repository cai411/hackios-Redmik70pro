"""Disassemble a VA range inside a split dyld shared cache sub-file.

Usage: cache_dis.py <subcache file> <VA_HEX> [LEN_HEX]
Works out the file offset from the sub-file's own _LINKEDIT-independent
mapping table (offset 0x10 = mappingOffset, 0x14 = mappingCount) and prints
capstone output with the slid VA for each instruction.
"""
import struct
import sys

import capstone

md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)


def mappings(path):
    d = open(path, 'rb').read(0x4000)
    moff, mcnt = struct.unpack_from('<II', d, 0x10)
    out = []
    for i in range(mcnt):
        base = moff + i * 32
        if base + 32 > len(d):
            break
        addr, size, foff, prot = struct.unpack_from('<QQQ', d, base)[:3] + (0,)
        addr, size, foff = struct.unpack_from('<QQQ', d, base)
        prot = struct.unpack_from('<I', d, base + 24)[0]
        out.append((addr, size, foff, prot))
    return out


def va_to_off(ms, va):
    for addr, size, foff, prot in ms:
        if addr <= va < addr + size:
            return foff + (va - addr), prot
    return None, None


def main(argv):
    path = argv[1]
    va = int(argv[2], 16)
    ln = int(argv[3], 16) if len(argv) > 3 else 0x100
    d = open(path, 'rb').read()
    ms = mappings(path)
    off, prot = va_to_off(ms, va)
    if off is None:
        print('VA %#x not in any mapping of %s' % (va, path))
        print('mappings:', [(hex(a), hex(s), hex(f)) for a, s, f, _ in ms])
        return 1
    code = d[off:off + ln]
    for ins in md.disasm(code, va):
        print('%#x  %-28s %s %s' % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
