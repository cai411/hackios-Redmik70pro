"""List the images embedded in a split dyld shared cache.

Walks every dyld_shared_cache_arm64e* file, finds Mach-O headers (MH_DYLIB /
MH_DYLINKER / MH_EXECUTE with cputype arm64e), and prints the install name and
__TEXT vmaddr once per image (duplicates across subcaches are collapsed).

usage: cache_images.py CACHE_DIR [SUBSTRING]
"""

import glob
import os
import struct
import sys

MAGIC = b'\xcf\xfa\xed\xfe'
CPU_ARM64E = 0x0100000C


def scan(path, out):
    with open(path, 'rb') as f:
        data = f.read()
    n = len(data)
    pos = 0
    while True:
        i = data.find(MAGIC, pos)
        if i < 0:
            return
        pos = i + 4
        if i % 4 or i + 32 > n:
            continue
        magic, cputype, cpusub, ftype, ncmds, sizeofcmds, flags, _ = struct.unpack_from(
            '<IiiIIIII', data, i)
        if cputype != CPU_ARM64E or ftype not in (6, 7, 2, 8, 1):
            continue
        off = i + 32
        text = None
        name = None
        ok = True
        for _ in range(min(ncmds, 200)):
            if off + 8 > n:
                ok = False
                break
            cmd, sz = struct.unpack_from('<II', data, off)
            if sz < 8 or off + sz > n:
                ok = False
                break
            if cmd == 0x19:
                seg = data[off + 8:off + 24].rstrip(b'\0').decode('latin1')
                vmaddr = struct.unpack_from('<Q', data, off + 24)[0]
                if seg == '__TEXT' and text is None:
                    text = vmaddr
            elif cmd == 0xD:
                noff = struct.unpack_from('<I', data, off + 8)[0]
                raw = data[off + noff:off + sz].split(b'\0')[0]
                name = raw.decode('latin1')
            off += sz
        if not ok or text is None:
            continue
        key = (text, name)
        if key in out:
            continue
        out[key] = os.path.basename(path)


def main(argv):
    cache_dir = argv[1]
    needle = argv[2].lower() if len(argv) > 2 else None
    out = {}
    for path in sorted(glob.glob(os.path.join(cache_dir, 'dyld_shared_cache_arm64e*'))):
        scan(path, out)
    rows = sorted(out.items(), key=lambda kv: kv[0][0])
    shown = 0
    for (text, name), src in rows:
        label = name or '(no id)'
        if needle and needle not in label.lower():
            continue
        print('0x%x  %s' % (text, label))
        shown += 1
    print('--- %d image(s) listed, %d unique total' % (shown, len(rows)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
