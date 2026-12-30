import struct, sys
# The kernel decides "this needs dyld" by LC_LOAD_DYLINKER, not by MH_DYLDLINK.
# Rewrite the commands it would act on into LC_NOTE, which it skips.
KILL = {0x80000034: "LC_DYLD_CHAINED_FIXUPS", 0x80000033: "LC_DYLD_EXPORTS_TRIE",
        0xe: "LC_LOAD_DYLINKER", 0x26: "LC_DYLD_ENVIRONMENT"}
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
    print("%-12s %s" % (p.split("\\")[-1], ", ".join(hit) or "nothing to do"))
