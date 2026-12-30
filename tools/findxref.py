"""Find instructions materialising a target VA (adrp+add/adrp+ldr pairs).

usage: findxref.py FILE VA|@FILE_OFFSET
"""

import struct
import sys

import stubnames


def main(argv):
    path = argv[1]
    d, segs, secs, _fix = stubnames.load(path)
    text = [s for s in segs if s['name'] == '__TEXT'][0]
    text_off = text['fileoff']
    target = argv[2]
    if target.startswith('@'):
        tva = text['vmaddr'] + (int(target[1:], 0) - text_off)
    else:
        tva = int(target, 0)
    page = tva & ~0xFFF
    off12 = tva & 0xFFF
    limit = len(d) - 16
    hits = []
    for off in range(text_off, text_off + text['filesize'] - 16, 4):
        ins = struct.unpack_from('<2I', d, off)
        first = ins[0]
        if (first & 0x9F000000) != 0x90000000:
            continue
        immlo = (first >> 29) & 3
        immhi = (first >> 5) & 0x7FFFF
        imm = immhi << 2 | immlo
        if imm & (1 << 20):
            imm -= 1 << 21
        pc = text['vmaddr'] + (off - text_off)
        if (pc & ~0xFFF) + (imm << 12) != page:
            continue
        second = ins[1]
        hit = False
        if (second & 0xFF800000) == 0x91000000 and ((second >> 10) & 0xFFF) == off12:
            hit = 'add'
        elif (second & 0xFFC00000) == 0xF9400000:
            got = page + ((second >> 10) & 0xFFF) * 8
            if got == tva:
                hit = 'ldr-literal'
        if hit:
            hits.append((pc, hit))
    for pc, kind in hits:
        print('0x%x %s' % (pc, kind))


if __name__ == '__main__':
    main(sys.argv)
