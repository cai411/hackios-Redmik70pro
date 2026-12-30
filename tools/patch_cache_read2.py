"""Tail-call _read() into launchd's cache buffer from the getter itself.

launchd sizes an anonymous buffer to /System/Library/xpc/launchd.plist and then parses it
without ever reading the file.  This patch keeps the existing allocation helper intact and
inserts read(fd, buf, st_size) in the getter, which already holds the fd in x19 and the size
in st_size.  x22 is saved by the getter prologue, so it is safe scratch.

usage: patch_cache_read2.py FILE
"""

import struct
import sys

import stubnames

GETTER = 0x10001B90C
ALLOC = 0x1000438A0
READ_STUB = 0x10005E6D8


def bl(src, dst):
    delta = (dst - src) >> 2
    assert -(1 << 25) <= delta < (1 << 25)
    return 0x94000000 | (delta & 0x3FFFFFF)


def main(path):
    data, segs, secs, fix = stubnames.load(path)
    with open(path, 'rb') as f:
        blob = bytearray(f.read())

    words = [
        0xF94043F4,                             # ldr  x20, [sp, #0x80]  ; st_size
        0xAA1403E0,                             # mov  x0, x20
        bl(GETTER + 8, ALLOC),                  # bl   alloc(size)
        0xAA0003F6,                             # mov  x22, x0            ; buf
        0xAA1603E1,                             # mov  x1, x22
        0xAA1303E0,                             # mov  x0, x19            ; fd
        0xAA1403E2,                             # mov  x2, x20            ; len
        bl(GETTER + 28, READ_STUB),             # bl   _read
        0xAA1603E0,                             # mov  x0, x22            ; keep buf as result
    ]

    off = stubnames.va_to_off(segs, GETTER)
    old = [struct.unpack_from('<I', blob, off + 4 * i)[0] for i in range(len(words))]
    for i, w in enumerate(words):
        struct.pack_into('<I', blob, off + 4 * i, w)
    print('0x%x: %s' % (GETTER, ' '.join('%08x' % o for o in old)))
    print('0x%x: %s' % (GETTER, ' '.join('%08x' % w for w in words)))

    with open(path, 'wb') as f:
        f.write(blob)


if __name__ == '__main__':
    main(sys.argv[1])
