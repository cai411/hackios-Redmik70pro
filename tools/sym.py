import os, struct, sys
D = r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld"
MAGIC = b'\xcf\xfa\xed\xfe'
imgs = {}
for n in sorted(os.listdir(D)):
    p = os.path.join(D, n)
    if not os.path.isfile(p): continue
    sz = os.path.getsize(p)
    if sz < 100000: continue
    with open(p, 'rb') as f:
        data = f.read()
    pos = 0
    while True:
        i = data.find(MAGIC, pos)
        if i < 0: break
        pos = i + 4
        if i % 4: continue
        try:
            magic, cputype, cpusub, ftype, ncmds, sizeofcmds, flags, _ = struct.unpack_from('<IiiIIIII', data, i)
        except Exception: continue
        if cputype != 0x0100000C or ftype not in (6, 7, 2, 8, 1): continue
        off = i + 32
        text = None; name = None; ok = False
        for _ in range(min(ncmds, 400)):
            if off + 8 > len(data): break
            cmd, csz = struct.unpack_from('<II', data, off)
            if csz < 8: break
            if cmd == 0x19:
                segname = data[off+8:off+24].rstrip(b'\0').decode('latin1')
                vmaddr, vmsize = struct.unpack_from('<QQ', data, off+24)
                if segname == '__TEXT':
                    text = vmaddr; ok = True
            elif cmd in (0xD, 0xC):
                noff = struct.unpack_from('<I', data, off+8)[0]
                s = data[off+noff:off+csz].split(b'\0', 1)[0].decode('latin1', 'replace')
                name = s
            off += csz
        if ok and name and text:
            imgs.setdefault(name, text)
print("images:", len(imgs))
order = sorted((va, nm) for nm, va in imgs.items())
import bisect
vas = [o[0] for o in order]
addrs = [int(a,16) for a in sys.argv[1:]]
slide = 0x136e8000
for a in addrs:
    u = a - slide if a > 0x100000000 else a
    k = bisect.bisect_right(vas, u) - 1
    if k < 0: print(f"{a:#x}: not found"); continue
    va, nm = order[k]
    print(f"{a:#x} -> unslid {u:#x} = {nm} + {u-va:#x} (base {va:#x})")
