#!/usr/bin/env python3
"""Print printable strings from a subcache file region.

usage: strdump.py FILE OFFSET LENGTH [MINLEN]
"""
import sys


def main(argv):
    path, off, ln = argv[1], int(argv[2], 0), int(argv[3], 0)
    minlen = int(argv[4]) if len(argv) > 4 else 6
    with open(path, 'rb') as f:
        f.seek(off)
        data = f.read(ln)
    cur = bytearray()
    start = 0
    for i, b in enumerate(data):
        if 32 <= b < 127:
            if not cur:
                start = i
            cur.append(b)
        else:
            if len(cur) >= minlen:
                print('0x%x  %s' % (off + start, cur.decode('latin-1')))
            cur.clear()
    if len(cur) >= minlen:
        print('0x%x  %s' % (off + start, cur.decode('latin-1')))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
