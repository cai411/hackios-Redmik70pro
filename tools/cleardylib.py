import struct, sys
for p in sys.argv[1:]:
    d = bytearray(open(p, "rb").read())
    flags = struct.unpack_from("<I", d, 24)[0]
    new = flags & ~0x4          # MH_DYLDLINK off: the kernel maps it itself, no dyld
    struct.pack_into("<I", d, 24, new)
    open(p, "wb").write(d)
    print("%-22s flags 0x%08x -> 0x%08x" % (p.split("\\")[-1], flags, new))
