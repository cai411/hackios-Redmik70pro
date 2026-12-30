"""Print the imported symbol names for stub call targets.

usage: stubat.py FILE 0x10005ed38 [0x...]
"""

import sys

import ann

path = sys.argv[1]
m = ann.stub_map(path)
for arg in sys.argv[2:]:
    va = int(arg, 16)
    print('0x%x -> %s' % (va, m.get(va)))
