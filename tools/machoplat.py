import struct, sys
d = open(sys.argv[1], "rb").read()
magic, cpu, sub, ft, ncmds, sz, flags = struct.unpack_from("<IiiIIII", d, 0)
print("magic %08x cpu %d sub %d filetype %d ncmds %d" % (magic, cpu, sub, ft, ncmds))
off = 32
NAMES = {0x32: "LC_BUILD_VERSION", 0x24: "LC_VERSION_MIN_MACOSX", 0x25: "LC_VERSION_MIN_IPHONEOS",
         0x2F: "LC_VERSION_MIN_TVOS", 0x30: "LC_VERSION_MIN_WATCHOS", 0x31: "LC_VERSION_MIN_OSX"}
PLAT = {1: "macOS", 2: "iOS", 3: "tvOS", 4: "watchOS", 5: "bridgeOS", 6: "Mac Catalyst",
        7: "iOS Simulator", 8: "tvOS Simulator", 9: "watchOS Simulator", 10: "DriverKit"}
for _ in range(ncmds):
    cmd, size = struct.unpack_from("<II", d, off)
    if cmd == 0x32:
        plat, minos, sdk, ntools = struct.unpack_from("<IIII", d, off + 8)
        print("  LC_BUILD_VERSION platform=%d (%s) minos=%08x sdk=%08x" % (plat, PLAT.get(plat, "?"), minos, sdk))
    elif cmd in NAMES:
        v, s = struct.unpack_from("<II", d, off + 8)
        print("  %s version=%08x sdk=%08x" % (NAMES[cmd], v, s))
    off += size
