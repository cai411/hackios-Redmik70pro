"""Find code that references the libobjc-trampolines strings, across all subcaches."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dis_va as V

TGT = {0x18044E4B6: 'path', 0x18044E4D6: 'fmt'}


def scan(addr, size, foff, path):
    words = np.fromfile(path, dtype=np.uint32, count=size // 4, offset=foff)
    sel = (words & np.uint32(0x9F000000)) == np.uint32(0x90000000)
    idx = np.nonzero(sel)[0]
    if idx.size == 0:
        return []
    ww = words[idx].astype(np.int64)
    immlo = (ww >> 29) & 3
    immhi = (ww >> 5) & 0x7FFFF
    imm = (immhi << 2) | immlo
    imm = np.where(imm >= 1 << 20, imm - (1 << 21), imm)
    pc = addr + idx.astype(np.int64) * 4
    page = (pc & ~0xFFF) + (imm << 12)
    out = []
    for t, label in TGT.items():
        for j in np.nonzero(page == (t & ~0xFFF))[0]:
            i = int(idx[j])
            for k in (1, 2, 3):
                if i + k >= words.size:
                    continue
                nx = int(words[i + k])
                if (nx & 0x7F000000) == 0x11000000 and ((nx >> 10) & 0xFFF) == (t & 0xFFF):
                    out.append((addr + (i + k) * 4, 'ADD', label))
                if (nx & 0xFFC00000) == 0xF9400000 and ((nx >> 10) & 0xFFF) == (t & 0xFFF):
                    out.append((addr + (i + k) * 4, 'LDR', label))
    return out


def main():
    total = 0
    for addr, size, foff, prot, path in V.MAPS:
        if not (prot & 4):
            continue
        hits = scan(addr, size, foff, path)
        total += len(hits)
        for h in hits:
            print('%s %s %s -> %s' % (os.path.basename(path), hex(h[0]), h[1], h[2]))
    print('hits', total)


if __name__ == '__main__':
    main()
