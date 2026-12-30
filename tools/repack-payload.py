#!/usr/bin/env python3
"""Repack an "XNUP" payload with a different cmdline (and optional extra entries).

  python tools/repack-payload.py -i dist/payload-unsec.bin -o dist/payload-x.bin \
      --cmdline "loader_return_after=15 launchd_unsecure_cache=/System/Library/xpc/launchd.plist"

Entries other than "cmdline" are kept byte for byte and in order.
"""
import argparse
import struct

MAGIC = 0x50554E58


def parse(blob):
    magic, size = struct.unpack_from('<II', blob, 0)
    if magic != MAGIC:
        raise SystemExit(f'not an XNUP payload: magic {magic:08x}')
    at, end = 8, 8 + size
    entries = []
    while at + 24 <= end:
        name, n, _res = struct.unpack_from('<16sII', blob, at)
        name = name.split(b'\0', 1)[0].decode()
        at += 24
        if not name:
            break
        entries.append((name, blob[at:at + n]))
        at += n + (-n % 16)
    return entries


def build(entries, cmdline, extra):
    body = b''

    def add(name, data):
        nonlocal body
        body += struct.pack('<16sII', name.encode(), len(data), 0) + data + b'\0' * (-len(data) % 16)

    for name, data in entries:
        if name == 'cmdline':
            continue
        add(name, data)
    if cmdline:
        add('cmdline', cmdline.encode() + b'\0')
    for spec in extra:
        name, path = spec.split('=', 1)
        add(name, open(path, 'rb').read())
    body += b'\0' * 24
    return struct.pack('<II', MAGIC, len(body)) + body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-i', '--input', required=True)
    ap.add_argument('-o', '--output', required=True)
    ap.add_argument('--cmdline', default=None)
    ap.add_argument('--add', action='append', default=[], metavar='NAME=FILE')
    args = ap.parse_args()

    entries = parse(open(args.input, 'rb').read())
    names = [n for n, _ in entries]
    old = dict(entries).get('cmdline', b'').rstrip(b'\0').decode(errors='replace')
    out = build(entries, args.cmdline if args.cmdline is not None else old, args.add)
    open(args.output, 'wb').write(out)
    print(f'{args.output}: {len(out)} bytes, entries {names}, cmdline {args.cmdline if args.cmdline is not None else old!r}')


if __name__ == '__main__':
    main()
