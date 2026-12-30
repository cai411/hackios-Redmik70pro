import struct, sys, os, zlib, hashlib

p = sys.argv[1]
d = open(p, 'rb').read()
print(f"file          : {p}")
print(f"size          : {len(d):,} B (0x{len(d):X})")

if d[:8] != b'ANDROID!':
    print("!! no ANDROID! magic; first32 =", d[:32].hex())
    sys.exit(1)

hdrver = struct.unpack('<I', d[40:44])[0]
print(f"header_version: {hdrver}  (at offset 40)")

if hdrver in (3, 4):
    kernel_size  = struct.unpack('<I', d[8:12])[0]
    ramdisk_size = struct.unpack('<I', d[12:16])[0]
    os_version   = struct.unpack('<I', d[16:20])[0]
    header_size  = struct.unpack('<I', d[20:24])[0]
    cmdline      = d[44:44 + 1536].split(b'\x00')[0].decode('ascii', 'replace')
    print(f"kernel_size   : {kernel_size:,} (0x{kernel_size:X})")
    print(f"ramdisk_size  : {ramdisk_size:,} (0x{ramdisk_size:X})")
    print(f"header_size   : {header_size}")
    print(f"cmdline       : {cmdline!r}")
    page = 2048
    off = (header_size + page - 1) // page * page
else:
    (kernel_size, kernel_addr, ramdisk_size, ramdisk_addr,
     second_size, second_addr, tags_addr, page, hdrver, os_version) = struct.unpack('<10I', d[8:48])
    print(f"kernel_size   : {kernel_size:,}\nramdisk_size  : {ramdisk_size:,}\npage  : {page}")
    off = page

def pages(n): return (n + page - 1) // page * page

kern = d[off:off + kernel_size]; o1 = off + pages(kernel_size)
rd   = d[o1:o1 + ramdisk_size];  o2 = o1 + pages(ramdisk_size)
print(f"\nkernel  @0x{off:X}..0x{o1:X}  first16 {kern[:16].hex()}")
print(f"ramdisk @0x{o1:X}..0x{o2:X}  first16 {rd[:16].hex() if rd else '(empty)'}")

if kern[:2] == b'\x1f\x8b':
    try:
        dec = zlib.decompressobj(16 + zlib.MAX_WBITS)
        fd = dec.decompress(kern)
        print(f"kernel = gzip OK -> {len(fd):,} B (0x{len(fd):X})")
        ref = os.path.join(os.path.dirname(p), 'SILICIUM_UEFI.fd')
        if os.path.exists(ref):
            r = open(ref, 'rb').read()
            print(f"  identical to SILICIUM_UEFI.fd : {fd == r}")
        print(f"  FV sig '_FVH' at 0x{fd.find(b'_FVH'):X}")
        for pat in (b'XNU', b'BootShim', b'manet'):
            print(f"  contains {pat!r} : {pat in fd}")
    except Exception as e:
        print("gzip FAILED:", e)
else:
    print("kernel not gzip (raw)")

# DTB
j = d.find(b'\xd0\x0d\xfe\xed')
if j >= 0:
    size = struct.unpack('>I', d[j + 4:j + 8])[0]
    print(f"\nDTB @0x{j:X} totalsize {size:,} (0x{size:X}) end 0x{j+size:X} file 0x{len(d):X} exact={j+size==len(d)}")
    blob = d[j:j + size]
    k = blob.find(b'qcom,')
    seen = []
    while 0 <= k < len(blob):
        e = blob.find(b'\x00', k)
        s = blob[k:e].decode('ascii', 'replace')
        if len(s) < 40 and s not in seen:
            seen.append(s)
        k = blob.find(b'qcom,', e)
    for s in seen[:12]:
        print("   ", s)
else:
    print("\n!! no DTB (\xd0\x0d\xfe\xed) in image")

print(f"\nsha256        : {hashlib.sha256(d).hexdigest()}")
