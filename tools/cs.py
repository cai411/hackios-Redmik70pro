"""Print C strings from a dyld shared cache file, filtered by substring.

usage: cs.py CACHE_FILE SUBSTRING [MAXHITS]
"""

import sys

PAGE_BASE = 0x180000000  # only correct for .01-style subcaches; printed as hint


def main(argv):
    path, needle = argv[1], argv[2]
    limit = int(argv[3]) if len(argv) > 3 else 40
    data = open(path, 'rb').read()
    n = len(data)
    hits = 0
    i = 0
    while i < n and hits < limit:
        if 32 <= data[i] < 127:
            j = i
            while j < n and (32 <= data[j] < 127 or data[j] in (9,)):
                j += 1
            s = data[i:j].decode('ascii', 'replace')
            if needle.lower() in s.lower():
                print('0x%x +0x%x: %s' % (PAGE_BASE + i, i, s[:200]))
                hits += 1
            i = j + 1
        else:
            i += 1
    if not hits:
        print('no match for %r' % needle)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
