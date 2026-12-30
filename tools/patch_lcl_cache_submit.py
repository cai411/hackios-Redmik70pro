"""Create a reversible launchd_cache_loader candidate that skips AMFI gating.

This is an offline experiment only. It leaves the source untouched and writes a
separate output. The four-instruction trampoline marks the existing trust flag
as accepted and jumps to the post-AMFI path, leaving cache parsing and launchd
memory submission code intact.

Usage: patch_lcl_cache_submit.py INPUT OUTPUT
"""
import hashlib
import struct
import sys
from pathlib import Path

if len(sys.argv) != 3:
    raise SystemExit(__doc__)

src, dst = map(Path, sys.argv[1:])
data = bytearray(src.read_bytes())
base = 0x100000000
patches = {
    # VA: expected original, replacement. __TEXT fileoff is 0 in this Mach-O.
    0x100000e24: (0x34002ce0, 0xaa1f03f9),  # mov x25, xzr
    0x100000e28: (0xaa0003f9, 0x52800028),  # mov w8, #1
    0x100000e2c: (0xb90027ff, 0xb90027e8),  # str w8, [sp, #0x24]
    0x100000e30: (0x90000028, 0x1400001b),  # b 0x100000e9c
}
# Validate every source word before writing anything.
for va, (expected, replacement) in patches.items():
    off = va - base
    actual = struct.unpack_from('<I', data, off)[0]
    if actual != expected:
        raise SystemExit(f"refusing patch at {va:#x}: expected {expected:#010x}, found {actual:#010x}")

for va, (_, replacement) in patches.items():
    struct.pack_into('<I', data, va - base, replacement)

dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_bytes(data)
print(f"input : {src} ({len(data)} bytes, sha256 {hashlib.sha256(src.read_bytes()).hexdigest()})")
print(f"output: {dst} ({len(data)} bytes, sha256 {hashlib.sha256(data).hexdigest()})")
for va, (old, new) in patches.items():
    print(f"{va:#x} file+{va-base:#x}: {old:08x} -> {new:08x}")
