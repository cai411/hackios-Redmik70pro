import struct, sys
for p in sys.argv[1:]:
    d = open(p,"rb").read()
    ncmds = struct.unpack_from("<I", d, 16)[0]
    off = 32
    segs = {}
    main = None
    for _ in range(ncmds):
        cmd, size = struct.unpack_from("<II", d, off)
        if cmd == 0x19:
            name = d[off+8:off+24].rstrip(b'\0').decode()
            vmaddr, vmsize, fileoff, filesize = struct.unpack_from("<QQQQ", d, off+24)
            segs[name] = (vmaddr, vmsize, fileoff, filesize)
        if cmd == 0x80000028:
            entryoff, stacksize = struct.unpack_from("<QQ", d, off+8)
            main = (entryoff, stacksize)
        off += size
    t = segs.get("__TEXT")
    print("%-12s __TEXT file %#x..%#x vm %#x..%#x | LC_MAIN entryoff %#x stack %#x %s" % (
        p.split("\\")[-1], t[2], t[2]+t[3], t[0], t[0]+t[1], main[0], main[1],
        "OK" if t[2] <= main[0] < t[2]+t[3] else "== OUTSIDE __TEXT =="))
    print("             total file %#x, __LINKEDIT %#x..%#x" % (len(d), segs["__LINKEDIT"][2], segs["__LINKEDIT"][2]+segs["__LINKEDIT"][3]))
