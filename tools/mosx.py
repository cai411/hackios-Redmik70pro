import struct, sys
p = sys.argv[1]
d = open(p,"rb").read()
ncmds = struct.unpack_from("<I", d, 16)[0]
off = 32
for _ in range(ncmds):
    cmd, size = struct.unpack_from("<II", d, off)
    if cmd == 0x19:
        seg = d[off+8:off+24].rstrip(b'\0').decode()
        vmaddr, vmsize, fileoff, filesize = struct.unpack_from("<QQQQ", d, off+24)
        print("seg %-12s vm %#x size %#x file %#x..%#x" % (seg, vmaddr, vmsize, fileoff, fileoff+filesize))
    if cmd == 0x80000034:
        dataoff, datasize = struct.unpack_from("<II", d, off+8)
        print("chained fixups: dataoff %#x datasize %d" % (dataoff, datasize))
        if datasize >= 8:
            print("   header:", d[dataoff:dataoff+min(datasize,32)].hex())
    if cmd == 0x2c:
        cryptoff, cryptsize, cryptid = struct.unpack_from("<III", d, off+8)
        print("encryption_info_64: off %#x size %#x cryptid %d" % (cryptoff, cryptsize, cryptid))
    if cmd == 0x31:
        print("note (was dyld command): cmdsize %d, first8 %s" % (size, d[off+8:off+16].hex()))
    off += size
