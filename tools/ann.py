"""Disassemble a VA range and name the stubs it calls.

usage: ann.py FILE START END
"""

import struct
import subprocess
import sys

import stubnames


def stub_map(path):
    d, segs, secs, fix = stubnames.load(path)
    blob = d[fix[0]:fix[0] + fix[1]]
    names, starts_off = stubnames.read_imports(blob)
    base = [s for s in segs if s['name'] == '__TEXT'][0]['vmaddr']
    out = {}
    for sname, sva, ssize in secs:
        if sname not in ('__stubs', '__auth_stubs'):
            continue
        step = 16 if sname == '__auth_stubs' else 12
        for i in range(ssize // step):
            sv = sva + i * step
            off = stubnames.va_to_off(segs, sv)
            if off is None:
                continue
            ins = struct.unpack_from('<4I', d, off)
            first, second, third = ins[0], ins[1], ins[2]
            if (first & 0x9F000000) != 0x90000000:
                continue
            immlo = (first >> 29) & 3
            immhi = (first >> 5) & 0x7FFFF
            imm = immhi << 2 | immlo
            if imm & (1 << 20):
                imm -= 1 << 21
            page = (sv & ~0xFFF) + (imm << 12)
            got = None
            if (second & 0xFF800000) == 0x91000000:
                got = page + ((second >> 10) & 0xFFF)
                if (third & 0xFFC00000) == 0xF9400000:
                    got += ((third >> 10) & 0xFFF) * 8
            elif (second & 0xFFC00000) == 0xF9400000:
                got = page + ((second >> 10) & 0xFFF) * 8
            if got is None:
                continue
            ordn = stubnames.bind_at(d, segs, blob, starts_off, base, got)
            if ordn is not None:
                out[sv] = names[ordn]
    return out


def main(argv):
    path, start, end = argv[1], int(argv[2], 0), int(argv[3], 0)
    stubs = stub_map(path)
    text = subprocess.run([sys.executable, 'tools/disrange.py', path, hex(start), hex(end)],
                          capture_output=True, text=True).stdout
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 4 and parts[1] == 'bl':
            tgt = int(parts[2].lstrip('#'), 16)
            if tgt in stubs:
                line = '%-44s ; %s' % (line, stubs[tgt])
        print(line)


if __name__ == '__main__':
    main(sys.argv)
