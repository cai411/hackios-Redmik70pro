import struct, sys
for p in sys.argv[1:]:
    d = open(p, "rb").read()
    magic, cpu, sub, ft, ncmds, sz, flags = struct.unpack_from("<IiiIIII", d, 0)
    names = []
    for bit, nm in ((0x1,"NOUNDEFS"),(0x2,"INCRLINK"),(0x4,"DYLDLINK"),(0x8,"BINDATLOAD"),
                    (0x10,"PREBOUND"),(0x20,"SPLIT_SEGS"),(0x80,"TWOLEVEL"),(0x100,"FORCE_FLAT"),
                    (0x200,"NOMULTIDEFS"),(0x400,"NOFIXPREBINDING"),(0x800,"PREBINDABLE"),
                    (0x200000,"PIE"),(0x1000000,"NO_HEAP_EXECUTION"),(0x20000000,"APP_EXTENSION_SAFE")):
        if flags & bit: names.append(nm)
    print("%-12s filetype=%d flags=0x%08x %s" % (p.split("\\")[-1], ft, flags, " ".join(names) or "-"))
