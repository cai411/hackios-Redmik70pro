"""Drop the job-flag gate that keeps launchd from handing its cache shmem to the loader.

At 0x1000455b0 launchd tests bit 2 of the boot task's flags word and jumps past the whole
shared-memory setup when it is clear; the cache loader is then spawned without the port
and launchd parses an all-zero buffer.  Replacing the test with a NOP makes launchd go on
to check the shmem object itself, so the log tells which side is missing.

usage: patch_shmem_gate.py FILE
"""

import struct
import sys

import stubnames

VA = 0x1000455b0
NOP = 0xD503201F


def main(path):
    data, segs, secs, fix = stubnames.load(path)
    with open(path, 'rb') as f:
        blob = bytearray(f.read())
    off = stubnames.va_to_off(segs, VA)
    old = struct.unpack_from('<I', blob, off)[0]
    struct.pack_into('<I', blob, off, NOP)
    print('0x%x: 0x%08x -> 0x%08x' % (VA, old, NOP))
    with open(path, 'wb') as f:
        f.write(blob)


if __name__ == '__main__':
    main(sys.argv[1])
