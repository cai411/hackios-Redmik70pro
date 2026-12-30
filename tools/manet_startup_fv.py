"""Build a standalone RAM2 Android v4 container for this exact local Mu FD."""
import argparse
import gzip
import json
import lzma
from pathlib import Path
import struct
from uuid import UUID
import zlib

from manet_startup_image import ROOT, FW, require, sha, verify as verify_ram1

OUTPUT = ROOT / "dist/startup-ram2a"
BOOT = "resident-manet-startup-ram2a.img"
DRIVER = "ManetStartup.efi"
GUID = UUID("a9f48e0e-814a-4269-9c69-09980232bc68").bytes_le
OUTER = 0x10000
BASE = 8
HEADER = 72


def read24(b, offset):
    return int.from_bytes(b[offset:offset+3], "little")


def u24(n):
    return n.to_bytes(3, "little")


def fix_file(header, size):
    h = bytearray(header)
    require(len(h) == 24 and h[17] == 0xaa and h[19] == 0 and h[23] == 0xf8, "FFS format")
    h[20:23] = u24(size)
    h[16] = (-sum(h[:16] + h[18:23])) & 255
    return bytes(h)


def unpack(fd):
    h = fd[OUTER:OUTER+24]
    n = read24(h, 20)
    require(48 < n <= len(fd)-OUTER and h == fix_file(h,n), "outer FFS")
    s = fd[OUTER+24:OUTER+n]
    require(read24(s,0) == n-24 and s[3] == 2 and s[4:20] ==
            UUID("ee4e5898-3914-4259-9d6e-dc7bd79403cf").bytes_le and
            s[20:24] == bytes.fromhex("18000100"), "LZMA section")
    require(not fd[OUTER+n:].strip(b"\xff"), "unexpected trailing FD file")
    raw = lzma.decompress(s[24:], format=lzma.FORMAT_ALONE, memlimit=64 << 20)
    length = len(raw) - BASE
    require(length < 10 << 20 and not length % 4096 and raw[:4] == b"\4\0\0\x19" and
            raw[4:8] == u24(length+4) + b"\x17" and raw[48:52] == b"_FVH" and
            struct.unpack_from("<Q", raw, BASE+32)[0] == length and
            struct.unpack_from("<II", raw, BASE+56) == (length//4096,4096) and
            sum(struct.unpack_from("<36H", raw, BASE)) % 65536 == 0, "inner FV header")
    return raw


def late_driver(pe):
    at = struct.unpack_from("<I", pe, 60)[0]
    require(pe[:2] == b"MZ" and pe[at:at+6] == b"PE\0\0\x64\xaa" and
            struct.unpack_from("<H",pe,at+24+68)[0] == 11 and
            all(k in pe for k in [b"manet-ram2", b"manet-ram2: FV dispatch", b"HackiOS Startup",
                                  b"iOS 27.2", b"manet: RAM boot only"]) and
            all(k not in pe for k in [b"oem dsu patch", b"watchdog test: not petting",
                                      "logdump".encode("utf-16le")]), "wrong boot services driver")
    # EFI_DEP_PUSH, then EFI_DEP_AND. End with EFI_DEP_END.
    protocols = ("26baccb1-6f42-11d4-bce7-0080c73c8881",  # CPU
                 "26baccb3-6f42-11d4-bce7-0080c73c8881",  # timer
                 "665e3ff5-46cc-11d4-9a38-0090273fc14d",  # watchdog
                 "665e3ff6-46cc-11d4-9a38-0090273fc14d",  # BDS
                 "9042a9de-23dc-4a38-96fb-7aded080516a")  # GOP
    depex = b"".join(b"\2" + UUID(g).bytes_le + (b"\3" if i else b"")
                     for i,g in enumerate(protocols)) + b"\10"
    def section(kind, data):
        return u24(4+len(data)) + bytes([kind]) + data
    body = section(0x13, depex)
    body += bytes(-len(body)%4) + section(0x10, pe)
    body += bytes(-len(body)%4) + section(0x15, "ManetStartup\0".encode("utf-16le"))
    return fix_file(GUID + bytes.fromhex("00aa0700000000f8"), len(body)+24) + body


def extend(raw, pe):
    pos = BASE + HEADER
    while raw[pos:pos+24] != b"\xff"*24:
        size = read24(raw,pos+20)
        require(24 <= size <= len(raw)-pos and raw[pos:pos+16] != GUID, "existing FFS")
        pos += (size + 7) & ~7
    require(not raw[pos:].strip(b"\xff"), "unexpected data after FV")
    body = bytearray(raw[:pos] + late_driver(pe))
    body.extend(b"\xff" * (-(len(body)-BASE) % 4096))
    length = len(body) - BASE
    body[4:7] = u24(length + 4)
    struct.pack_into("<Q", body, BASE+32, length)
    struct.pack_into("<I", body, BASE+56, length//4096)
    struct.pack_into("<H", body, BASE+50, 0)
    struct.pack_into("<H", body, BASE+50, -sum(struct.unpack_from("<36H", body, BASE)) & 65535)
    return bytes(body)


def inputs():
    verify_ram1()
    fd, shim, dtb = [(FW / name).read_bytes() for name in
                     ("SILICIUM_UEFI.fd", "BootShim.bin", "device-tree.dtb")]
    require(sha(fd) == "e7771b07b8aedbf91ea7f2c40aa91895ac45bbf4c10af274833a93edc307c0a4",
            "unexpected board FD")
    return fd, shim, dtb


def encode_volume(raw):
    """EDK2 uses a known byte count and no end-of-payload marker."""
    import ctypes as c
    lib = c.CDLL("liblzma.so.5")
    class Filter(c.Structure):
        _fields_ = [("id",c.c_uint64), ("options",c.c_void_p)]
    # Opaque, zero-initialized storage for liblzma's preset. Preset 7 uses
    # 16 MiB and 3/0/2. LZMA1EXT with ext_flags=0 omits the end marker.
    opts = (c.c_uint64*128)()
    lib.lzma_lzma_preset.argtypes = [c.c_void_p,c.c_uint32]
    lib.lzma_lzma_preset.restype = c.c_uint8
    require(not lib.lzma_lzma_preset(opts, 7), "bad preset")
    filters = (Filter*2)(Filter(0x4000000000000002,c.addressof(opts)),Filter(2**64-1,None))
    props = c.create_string_buffer(5)
    lib.lzma_properties_encode.argtypes = [c.POINTER(Filter),c.c_void_p]
    require(not lib.lzma_properties_encode(filters,props) and props.raw==bytes.fromhex("5d00000001"),
            "unexpected LZMA1 properties")
    buf = c.create_string_buffer(3<<20)
    size = c.c_size_t()
    lib.lzma_raw_buffer_encode.argtypes = [c.POINTER(Filter),c.c_void_p,c.c_char_p,c.c_size_t,
                                           c.c_void_p,c.POINTER(c.c_size_t),c.c_size_t]
    require(not lib.lzma_raw_buffer_encode(filters,None,raw,len(raw),buf,c.byref(size),len(buf)),
            "LZMA1EXT encoding failed")
    return props.raw + struct.pack("<Q",len(raw)) + buf.raw[:size.value]


def build(pe):
    fd, shim, dtb = inputs()
    raw = extend(unpack(fd), pe)
    packed = encode_volume(raw)
    size = len(packed) + 48
    result = fd[:OUTER] + fix_file(fd[OUTER:OUTER+24], size) + u24(size-24)
    result += fd[OUTER+27:OUTER+48] + packed
    require(len(result) <= len(fd), "compressed FV overflow")
    kernel = gzip.compress(shim + result.ljust(len(fd), b"\xff"), 6, mtime=0) + dtb
    header = struct.pack("<8sIIII16sI", b"ANDROID!", len(kernel), 0, 0, 1584, bytes(16), 4)
    return header.ljust(4096,b"\0") + kernel + bytes(-len(kernel)%4096)


def version(keys):
    return "manet-ram2c" if keys=="896" else "manet-ram2b" if keys else "manet-ram2"


def inspect(data, pe, keys=False):
    require(version(keys).encode()+b"\0" in pe and (b"manet-keys: " in pe)==bool(keys)
            and (b"all released, polling armed" in pe)==(keys=="896"),
            "unexpected key tracing profile")
    fd, shim, dtb = inputs()
    size = struct.unpack_from("<I",data,8)[0]
    require(data[:4096] == struct.pack("<8sIIII16sI", b"ANDROID!",size,0,0,1584,bytes(16),4)
            .ljust(4096,b"\0") and data[4096+size:] == bytes(-size%4096), "boot header")
    stream = zlib.decompressobj(31)
    blob = stream.decompress(data[4096:4096+size], 4<<20)
    require(stream.eof and stream.unused_data == dtb and len(blob) == len(shim)+len(fd)
            and blob.startswith(shim+fd[:OUTER]), "shim, SEC, DTB or kernel length")
    current = blob[len(shim):]
    require(current[OUTER:OUTER+16] == fd[OUTER:OUTER+16] and current[OUTER+18:OUTER+20] ==
            fd[OUTER+18:OUTER+20] and unpack(current)==extend(unpack(fd),pe), "FV round trip")
    return dict(sha256=sha(data), bytes=len(data), fd_sha256=sha(current), driver_sha256=sha(pe),
                shim_sha256=sha(shim), dtb_sha256=sha(dtb), version=version(keys))


def package(keys=False):
    if keys=="896":
        return ROOT/"dist/startup-ram2c", "resident-manet-startup-ram2c.img"
    if keys:
        return ROOT/"dist/startup-ram2b", "resident-manet-startup-ram2b.img"
    return OUTPUT, BOOT


def verify(keys=False):
    directory, name = package(keys)
    info = inspect((directory/name).read_bytes(), (directory/DRIVER).read_bytes(), keys)
    require(json.loads((directory/"verified.json").read_text()) == info, "RAM2 build changed")
    return {"startup":info}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--keys", action="store_true", help="Separate RAM2b key diagnostic build")
    options.add_argument("--keys896", dest="keys", action="store_const", const="896",
                         help="RAM2c with the observed manet arbiter layout")
    args = parser.parse_args()
    directory, name = package(args.keys)
    if args.build:
        driver = args.build.read_bytes()
        data = build(driver)
        info = inspect(data, driver, args.keys)
        if directory.exists():
            require((directory/name).read_bytes()==data and (directory/DRIVER).read_bytes()==driver,
                    "existing RAM2 differs")
        else:
            directory.mkdir()
            for filename, buf in [(name,data),(DRIVER,driver),
                              ("verified.json",(json.dumps(info,indent=2)+"\n").encode()),
                              ("FONT-LICENSE.txt",(ROOT/"dist/startup-ram1/FONT-LICENSE.txt").read_bytes())]:
                with (directory/filename).open("xb") as f:
                    f.write(buf)
    print(json.dumps(verify(args.keys),indent=2))
