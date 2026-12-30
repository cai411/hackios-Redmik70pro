"""Disassemble a VA range of the dyld shared cache in the tree.

usage: dis_va.py STARTVA ENDVA [--nolabel]
Prints file/offset for every mapping touched and the instructions with
bl targets named by their nearest known symbol-ish string.
"""
import mmap, struct, os, sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

D = r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld"


def cache_files():
    out = [os.path.join(D, 'dyld_shared_cache_arm64e')]
    for n in sorted(os.listdir(D)):
        if n.startswith('dyld_shared_cache_arm64e.'):
            p = os.path.join(D, n)
            if os.path.isfile(p):
                out.append(p)
    return out


MAPS = []
for path in cache_files():
    with open(path, 'rb') as f:
        head = f.read(0x40)
    if head[:7] != b'dyld_v1':
        continue
    moff = struct.unpack_from('<I', head, 0x10)[0]
    mcnt = struct.unpack_from('<I', head, 0x14)[0]
    if not moff or not mcnt:
        continue
    with open(path, 'rb') as f:
        f.seek(moff)
        raw = f.read(mcnt * 32)
    for i in range(mcnt):
        addr, size, foff, maxprot, initprot = struct.unpack_from('<QQQII', raw, i * 32)
        if size:
            MAPS.append((addr, size, foff, initprot, path))


def find(va):
    for addr, size, foff, initprot, path in MAPS:
        if addr <= va < addr + size:
            return addr, size, foff, initprot, path
    return None


def main():
    start = int(sys.argv[1], 16)
    end = int(sys.argv[2], 16)
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    md.detail = True
    va = start
    while va < end:
        hit = find(va)
        if hit is None:
            print('0x%x: unmapped' % va)
            return 1
        addr, size, foff, prot, path = hit
        stop = min(end, addr + size)
        with open(path, 'rb') as f:
            f.seek(foff + (va - addr))
            blob = f.read(stop - va)
        print('== %s +0x%x  (va 0x%x..0x%x prot %d)' %
              (os.path.basename(path), foff + (va - addr), va, stop, prot))
        for ins in md.disasm(blob, va):
            extra = ''
            if ins.mnemonic in ('bl', 'b') and ins.operands:
                extra = '   -> 0x%x' % ins.operands[0].imm
            print('  0x%x  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, extra))
        va = stop
    return 0


if __name__ == '__main__':
    sys.exit(main())
