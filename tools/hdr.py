#!/usr/bin/env python3
"""Print an Android boot image header."""
import struct
import sys

d = open(sys.argv[1], 'rb').read()
print('magic', d[:8])
ks, rs, osv, hs = struct.unpack('<IIII', d[8:24])
print(f'kernel_size={ks} ramdisk_size={rs} os_version={osv:#x} header_size={hs} '
      f'header_version={struct.unpack("<I", d[40:44])[0]}')
print('cmdline:', d[44:44 + 128].split(b'\0')[0])
print('file size', len(d))
