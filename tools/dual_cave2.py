#!/usr/bin/env python3
"""Second cave: make libobjc's trampoline allocator hand back a fixed stub.

Site 0x180424e88 sits after the (patched) dlsym wrapper has filled the pool and
before the slot/index arithmetic that assumes Apple's own trampoline image. The
cave returns the shared stub from tools/cave_tramp.s and jumps to the function
epilogue, so no pool bookkeeping runs.
"""
import struct
import sys

CACHE = r'D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld\dyld_shared_cache_arm64e.01'
SUB_BASE = 0x180400000
SITE = 0x180424e88
ORIG = 0xf9442ad1
EPILOGUE = 0x180424efc
CAVE2 = 0x1804423c0

def word(va):
    with open(CACHE, 'rb') as f:
        f.seek(va - SUB_BASE)
        return struct.unpack('<I', f.read(4))[0]

def put(va, data):
    with open(CACHE, 'r+b') as f:
        f.seek(va - SUB_BASE)
        f.write(data)

def b_enc(here, target):
    off = (target - here) >> 2
    assert -(1 << 25) <= off < (1 << 25), off
    return 0x14000000 | (off & 0x03ffffff)

def main():
    cur = word(SITE)
    if cur != ORIG:
        print(f'site word {cur:08x} != {ORIG:08x}', file=sys.stderr)
        return 1
    region = open(CACHE, 'rb')
    region.seek(CAVE2 - SUB_BASE)
    if any(region.read(0x20)):
        print('cave2 region is not zero', file=sys.stderr)
        return 1
    region.close()

    impl = CAVE2 + 8
    imm = impl - CAVE2
    adr = 0x10000000 | ((imm & 3) << 29) | ((imm >> 2) << 5) | 0
    words = [
        adr,
        b_enc(CAVE2 + 4, EPILOGUE),
        0xf9400808,   # ldr x8, [x0, #0x10]
        0xd61f0100,   # br x8
        b_enc(SITE, CAVE2),
    ]
    put(CAVE2, b''.join(struct.pack('<I', w) for w in words[:4]))
    put(SITE, struct.pack('<I', words[4]))
    print(f'cave2 at {CAVE2:#x} words ' + ' '.join(f'{w:08x}' for w in words[:4]))
    print(f'site {SITE:#x}: {ORIG:08x} -> {words[4]:08x}')
    return 0

if __name__ == '__main__':
    sys.exit(main())
