"""Make launchd fill its cache buffer from the real file instead of zero pages.

launchd allocates an anonymous page-rounded buffer sized to
/System/Library/xpc/launchd.plist and then parses it without ever reading the file, so the
parse always sees zero bytes and every cache load fails.  This patch inserts a small
_read() into the file's code cave and calls it right after the allocation, using the fd the
getter already holds in x19.

cave 0x10005F7EC : read(fd, buf, len) then return buf
getter 0x10001B910 : size -> allocate -> read -> keep buf in x0

usage: patch_cache_read.py FILE
"""

import struct
import sys

import stubnames

CAVE = 0x10005F7EC
READ_STUB = 0x10005E6D8
ALLOC = 0x1000438A0
GETTER = 0x10001B910

MOV_X29_SP = 0x910003FD
STP_X29_X30_PRE = 0xA9BE7BFD
LDP_X29_X30_POST = 0xA8C27BFD
RET = 0xD65F03C0
NOP = 0xD503201F


def bl(src, dst):
    delta = (dst - src) >> 2
    assert -(1 << 25) <= delta < (1 << 25)
    return 0x94000000 | (delta & 0x3FFFFFF)


def enc_str_x1_sp8():
    # str x1, [sp, #8]  -> 1111 1001 00 imm12 Rn Rt
    return 0xF9000000 | ((8 // 8) << 10) | (31 << 5) | 1


def enc_ldr_x0_sp8():
    return 0xF9400000 | ((8 // 8) << 10) | (31 << 5) | 0


def main(path):
    data, segs, secs, fix = stubnames.load(path)
    with open(path, 'rb') as f:
        blob = bytearray(f.read())

    def put(va, words):
        off = stubnames.va_to_off(segs, va)
        old = [struct.unpack_from('<I', blob, off + 4 * i)[0] for i in range(len(words))]
        for i, w in enumerate(words):
            struct.pack_into('<I', blob, off + 4 * i, w)
        print('0x%x: %s -> %s' % (va, ' '.join('%08x' % o for o in old),
                                  ' '.join('%08x' % w for w in words)))

    cave = [
        STP_X29_X30_PRE,
        MOV_X29_SP,
        enc_str_x1_sp8(),
        bl(CAVE + 12, READ_STUB),
        enc_ldr_x0_sp8(),
        LDP_X29_X30_POST,
        RET,
    ]
    put(CAVE, cave)

    getter = [
        0xF94043F4,                 # ldr  x20, [sp, #0x80]   ; st_size
        0xAA1403E0,                 # mov  x0, x20
        bl(GETTER + 8, ALLOC),      # bl   alloc(size)
        0xAA0003E1,                 # mov  x1, x0              ; buf
        0xAA1303E0,                 # mov  x0, x19             ; fd
        0xAA1403E2,                 # mov  x2, x20             ; len
        bl(GETTER + 24, CAVE),      # bl   cave(fd, buf, len)
        NOP,
    ]
    put(GETTER, getter)

    with open(path, 'wb') as f:
        f.write(blob)


if __name__ == '__main__':
    main(sys.argv[1])
