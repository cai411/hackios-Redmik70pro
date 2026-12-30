"""Print printable strings in a file offset range.

usage: strsf.py FILE FROM_HEX [TO_HEX] [MINLEN]
"""

import re
import sys

path = sys.argv[1]
lo = int(sys.argv[2], 16)
hi = int(sys.argv[3], 16) if len(sys.argv) > 3 else 1 << 62
minlen = int(sys.argv[4]) if len(sys.argv) > 4 else 4
data = open(path, 'rb').read()
n = 0
for m in re.finditer(rb'[\x20-\x7e]{%d,}' % minlen, data):
    if lo <= m.start() < hi:
        print('0x%x %s' % (m.start(), m.group().decode()))
        n += 1
print('# %d' % n)
