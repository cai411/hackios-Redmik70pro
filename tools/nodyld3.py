import struct, sys
# LC_NOTE is 40 bytes; the command we are replacing is 32, and load_machfile
# walks commands by cmdsize and checks what it finds -> LOAD_BADMACHO.
# LC_ID_DYLINKER has exactly the layout of LC_LOAD_DYLINKER and is ignored.
for p in sys.argv[1:]:
    d = bytearray(open(p, "rb").read())
    ncmds = struct.unpack_from("<I", d, 16)[0]
    off = 32
    hits = 0
    for _ in range(ncmds):
        cmd, size = struct.unpack_from("<II", d, off)
        if cmd == 0xe:
            struct.pack_into("<I", d, off, 0xf)
            hits += 1
        off += size
    open(p, "wb").write(d)
    print("%-12s LC_LOAD_DYLINKER -> LC_ID_DYLINKER (%d)" % (p.split("\\")[-1], hits))
