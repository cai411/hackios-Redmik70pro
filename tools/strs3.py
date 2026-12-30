"""Print printable strings from a binary, filtered by keywords.

usage: strs.py FILE [keyword ...]
"""

import re
import sys

path = sys.argv[1]
keys = sys.argv[2:]
data = open(path, 'rb').read()
seen = 0
for m in re.finditer(rb'[\x20-\x7e]{6,}', data):
    s = m.group().decode()
    if keys and not any(k in s for k in keys):
        continue
    print('0x%x %s' % (m.start(), s))
    seen += 1
print('# %d strings' % seen)
