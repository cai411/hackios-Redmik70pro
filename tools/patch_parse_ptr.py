"""Make launchd's cache-parse failure line print the data pointer it was given.

The failure path at 0x10001ba5c logs "Unable to parse MRM cache" with no arguments.
Three instruction slots are rewritten so that the same log call carries x20 (the byte
pointer from _xpc_data_get_bytes_ptr) as its first vararg, and the format string is
replaced in place by "parse ptr=%p".  Nothing else in the function changes, and the
page hashes are redone by resign_adhoc.py afterwards.

usage: patch_parse_ptr.py FILE
"""

import struct
import sys

import stubnames

TEXT_VA = 0x10001ba5c
PATCH = {
    # movz w8, #3          -> movz w0, #5
    0x10001ba5c: 0x528000a0,
    # movk w8, #1, lsl 16  -> movk w0, #1, lsl 16
    0x10001ba60: 0x72a00020,
    # add  w0, w8, #2      -> str  x20, [sp]
    0x10001ba6c: 0xf90003f4,
}
STR_VA = 0x100068ddc
NEW_STR = b'parse ptr=%p'
STR_SLOT = 24


def main(path):
    data, segs, secs, fix = stubnames.load(path)
    with open(path, 'rb') as f:
        blob = bytearray(f.read())
    for va, word in PATCH.items():
        off = stubnames.va_to_off(segs, va)
        old = struct.unpack_from('<I', blob, off)[0]
        struct.pack_into('<I', blob, off, word)
        print('0x%x: 0x%08x -> 0x%08x' % (va, old, word))
    soff = stubnames.va_to_off(segs, STR_VA)
    old = bytes(blob[soff:soff + STR_SLOT])
    new = NEW_STR + b'\0' * (STR_SLOT - len(NEW_STR))
    blob[soff:soff + STR_SLOT] = new
    print('%r -> %r' % (old.rstrip(b'\0').decode(), NEW_STR.decode()))
    with open(path, 'wb') as f:
        f.write(blob)


if __name__ == '__main__':
    main(sys.argv[1])
