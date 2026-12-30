#!/usr/bin/env python3
"""Carve BootShim.bin out of a Mu-Silicium boot image (BootShim + UEFI + payload gzipped as "kernel")."""
import gzip
import struct
import sys

d = open(sys.argv[1], 'rb').read()
if d[:8] != b'ANDROID!':
    sys.exit('not an Android boot image')
ks, rs, osv, hs = struct.unpack('<IIII', d[8:24])
print(f'kernel_size={ks} ramdisk={rs} header_size={hs} header_version={struct.unpack("<I", d[40:44])[0]}')
k = d[hs:hs + ks]
print(f'kernel head: {k[:16].hex()}')
try:
    raw = gzip.decompress(k)
    print(f'decompressed {len(raw)} bytes')
except Exception as e:
    print(f'not gzip ({e}); using the kernel as laid out')
    raw = k
print(f'raw {len(raw)} bytes')
at = raw.find(b'_FVH')
print(f'_FVH at 0x{at:x}')
if at < 0:
    sys.exit('no FV header inside: not the (BootShim+UEFI) layout')
out = raw[:at]
print(f'BootShim candidate: {len(out)} bytes, first 32: {out[:32].hex()}')
open(sys.argv[2], 'wb').write(out)
