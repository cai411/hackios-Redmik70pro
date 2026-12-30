import mmap, struct, sys, os
p = r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld\dyld_shared_cache_arm64e.15"
target = 0x1dc08a3f0 - 0x1ff34000
f = open(p, 'rb'); m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
needle = b'\xcf\xfa\xed\xfe'
pos = 0; found = 0
while True:
    i = m.find(needle, pos, 0x7D44000)
    if i < 0: break
    pos = i + 4
    if i % 4: continue
    try:
        magic, cputype, cpusub, filetype, ncmds, sizeofcmds, flags, res = struct.unpack_from('<IiiIIIII', m, i)
    except Exception:
        continue
    if cputype != 0x0100000C: continue
    off = i + 32; text = None; path = None; nc = 0
    ok = True
    for _ in range(min(ncmds, 200)):
        if off + 8 > len(m): ok = False; break
        cmd, sz = struct.unpack_from('<II', m, off)
        if sz < 8: ok = False; break
        if cmd == 0x19:  # LC_SEGMENT_64
            segname = m[off+8:off+24].rstrip(b'\0').decode('latin1')
            vmaddr, vmsize, fileoff, filesize = struct.unpack_from('<QQQQ', m, off+24)
            if segname == '__TEXT':
                text = (vmaddr, vmsize)
        elif cmd in (0xD, 0x1F):  # LC_ID_DYLIB
            nameoff = struct.unpack_from('<I', m, off+8)[0]
            s = off + nameoff
            e = m.find(b'\0', s, s+400)
            path = m[s:e].decode('latin1')
        off += sz; nc += 1
    if not ok or not text: continue
    a, sz2 = text
    if a <= target < a + sz2:
        found += 1
        print('HIT file 0x%x vmaddr 0x%x vmsize 0x%x target 0x%x +0x%x path %s' % (i, a, sz2, target, target - a, path))
print('done, hits=%d, target=0x%x' % (found, target))
