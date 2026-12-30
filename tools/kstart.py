#!/usr/bin/env python3
"""Where does the kernel actually start in this boot image?"""
import sys

d = open(sys.argv[1], 'rb').read()
for off in (1584, 2048, 4096):
    if off + 4 <= len(d):
        print(f'{off:>5}: {d[off:off + 4].hex()}  {d[off:off + 8]!r}')
