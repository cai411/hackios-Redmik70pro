"""Print the C strings at one or more virtual addresses.

usage: strva.py FILE 0x100068ce8 [0x... ...]
"""

import sys

import stubnames

path = sys.argv[1]
data, segs, secs, fix = stubnames.load(path)
for arg in sys.argv[2:]:
    va = int(arg, 16)
    off = stubnames.va_to_off(segs, va)
    if off is None:
        print('%s: <not mapped>' % arg)
        continue
    end = data.find(b'\0', off)
    s = data[off:end if end >= 0 else off + 200]
    try:
        text = s.decode('utf-8')
    except UnicodeDecodeError:
        text = repr(s)
    print('%s -> %r' % (arg, text))
