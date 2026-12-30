"""Rewrite the launchd cache-parse failure format string in place.

usage: patch_parse_fmt.py FILE 'new format'
"""

import sys

import stubnames

STR_VA = 0x100068ddc
SLOT = 64


def main(path, text):
    data, segs, secs, fix = stubnames.load(path)
    with open(path, 'rb') as f:
        blob = bytearray(f.read())
    off = stubnames.va_to_off(segs, STR_VA)
    new = text.encode() + b'\0'
    if len(new) > SLOT:
        raise SystemExit('string too long')
    old = bytes(blob[off:off + SLOT]).split(b'\0')[0]
    blob[off:off + len(new)] = new
    print('%r -> %r' % (old.decode(), text))
    with open(path, 'wb') as f:
        f.write(blob)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
