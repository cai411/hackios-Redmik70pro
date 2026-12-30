import struct, sys
d = open(sys.argv[1], "rb").read()
magic, cpu, sub, ft, ncmds, sz, flags = struct.unpack_from("<IiiIIII", d, 0)
off = 32
for _ in range(ncmds):
    cmd, size = struct.unpack_from("<II", d, off)
    if cmd in (0xc, 0xd, 0x18 | 0x80000000, 0x1f | 0x80000000, 0x80000023, 0x8000001f):
        pass
    if cmd == 0xc:      # LC_LOAD_DYLIB
        name_off = struct.unpack_from("<I", d, off + 8)[0]
        nm = d[off+name_off:off+size].split(b'\0')[0].decode()
        print("LC_LOAD_DYLIB      ", nm)
    elif cmd == 0xd:    # LC_ID_DYLIB
        name_off = struct.unpack_from("<I", d, off + 8)[0]
        nm = d[off+name_off:off+size].split(b'\0')[0].decode()
        print("LC_ID_DYLIB        ", nm)
    elif cmd == 0x80000022:  # LC_DYLD_INFO_ONLY
        print("LC_DYLD_INFO_ONLY   present")
    elif cmd == 0x32:
        print("LC_BUILD_VERSION    platform=%d" % struct.unpack_from("<I", d, off+8)[0])
    elif cmd == 2:      # LC_SYMTAB
        print("LC_SYMTAB           present")
    elif cmd == 0xb:    # LC_DYSYMTAB
        print("LC_DYSYMTAB         present")
    off += size
print("--- cmd list:", [hex(struct.unpack_from("<I", d, 32 + sum(struct.unpack_from("<II", d, 32)[1] for _ in range(0))) [0])])
