import struct, sys
# Only LC_LOAD_DYLINKER makes the kernel hand the file to dyld. Keep the
# chained-fixups table so the kernel can still slide a PIE image.
KILL = {0xe: "LC_LOAD_DYLINKER", 0x26: "LC_DYLD_ENVIRONMENT"}
NOTE = 0x31
for p in sys.argv[1:]:
    d = bytearray(open(p, "rb").read())
    ncmds = struct.unpack_from("<I", d, 16)[0]
    off = 32
    hit = []
    for _ in range(ncmds):
        cmd, size = struct.unpack_from("<II", d, off)
        if cmd in KILL:
            struct.pack_into("<I", d, off, NOTE)
            hit.append(KILL[cmd])
        off += size
    open(p, "wb").write(d)
    print("%-12s %s" % (p.split("\\")[-1], ", ".join(hit) or "nothing"))
