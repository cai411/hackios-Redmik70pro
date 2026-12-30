#!/usr/bin/env python3
"""Build a Mu-Silicium platform package (manetPkg) for the Redmi K70 Pro.

Reads the inner firmware volumes cut out of the phone's own uefi_a partition,
re-emits every DXE as Binaries/manet/... .efi + .inf (the layout UEFIReader
writes), and applies the four Lanai boot patches that shennong/giulia need.
"""
import hashlib
import os
import struct
import uuid

ROOT = "uefi-manet"
BIN = os.path.join(ROOT, "Binaries", "manet", "QcomPkg", "Drivers")
APP = os.path.join(ROOT, "Binaries", "manet", "QcomPkg", "Application")

PATCHES = {
    "ClockDxe": [(0xA810, bytes.fromhex("e0031f2a"), "bl DCDDisableDependencies -> mov w0,wzr")],
    "SPMI": [(0x154C, bytes.fromhex("e0031f2ac0035fd6"), "spmi transaction -> mov w0,wzr; ret")],
    "PmicDxe": [
        (0x1DAB4, bytes.fromhex("e0031f2ac0035fd6"), "smbus wrapper -> mov w0,wzr; ret"),
        (0x1694, bytes.fromhex("e0031f2a"), "dead-battery bl -> mov w0,wzr"),
    ],
    "UFSDxe": [(0xB008, bytes.fromhex("21008052db060094"), "TUR -> mov w1,#1; bl START STOP UNIT")],
}
# expected original bytes, checked before patching
EXPECT = {
    "ClockDxe": {0xA810: "96ffff97"},
    "SPMI": {0x154C: "400500b4"},
    "PmicDxe": {0x1DAB4: "fd7bbfa9", 0x1694: "564b0094"},
    "UFSDxe": {0xB008: "9106009480fdff35"},
}


def sections(buf, start, end):
    p = start
    while p + 4 <= end:
        ssz = int.from_bytes(buf[p:p + 3], "little")
        stype = buf[p + 3]
        if ssz < 4 or p + ssz > end:
            return
        yield stype, p, ssz
        p = (p + ssz + 3) & ~3


def ffs_files(buf, fv_off, fv_len):
    hdr_len = struct.unpack_from("<H", buf, fv_off + 0x30)[0]
    p, end = fv_off + hdr_len, fv_off + fv_len
    while p + 24 <= end:
        ftype = buf[p + 18]
        size = int.from_bytes(buf[p + 20:p + 23], "little")
        if size == 0xFFFFFF or size < 24 or p + size > end:
            return
        if ftype not in (0x00, 0xFF):
            yield p, size, ftype
        p = (p + (8 if ftype == 0x00 else size) + 7) & ~7


def find_fvs(buf):
    out, off = [], 0
    while True:
        i = buf.find(b"_FVH", off)
        if i < 0:
            return out
        s = i - 0x28
        if s >= 0:
            flen = struct.unpack_from("<Q", buf, s + 0x20)[0]
            if 0x48 <= flen and s + flen <= len(buf):
                out.append((s, flen))
        off = i + 4


MODTYPE = {0x05: "DXE_CORE", 0x07: "DXE_DRIVER", 0x09: "UEFI_APPLICATION"}
INF_TMPL = """## @file
#  {name} - taken from the Redmi K70 Pro (manet) uefi_a volume,
#  BOOT.MXF.2.1-01919.2-LANAI-1.78639.7.93787.2
#
##
[Defines]
  INF_VERSION    = 0x00010005
  BASE_NAME      = {name}
  FILE_GUID      = {guid}
  MODULE_TYPE    = {mtype}
  VERSION_STRING = 1.0

[Binaries.AARCH64]
  PE32|{name}.efi|*
"""

written = []
log = []
for vol in (0, 1):
    buf = open(f"inner_{vol}.fv", "rb").read()
    for fv_off, fv_len in find_fvs(buf):
        for off, size, ftype in ffs_files(buf, fv_off, fv_len):
            guid = uuid.UUID(bytes_le=buf[off:off + 16])
            label, pe = None, None
            for stype, so, ssz in sections(buf, off + 24, off + size):
                if stype == 0x15:
                    label = buf[so + 4:so + ssz].decode("utf-16-le", "ignore").rstrip("\x00")
                elif stype == 0x10:
                    pe = (so + 4, ssz - 4)
            if not pe:
                continue
            name = label or str(guid)[:8]
            data = bytearray(buf[pe[0]:pe[0] + pe[1]])
            mtype = MODTYPE.get(ftype, "DXE_DRIVER")

            if name in PATCHES:
                for pa, new, why in PATCHES[name]:
                    exp = EXPECT[name].get(pa)
                    if exp:
                        got = data[pa:pa + len(exp) // 2].hex()
                        if got != exp:
                            log.append(f"!! {name} @{pa:#x}: expected {exp} got {got} - SKIPPED")
                            continue
                    data[pa:pa + len(new)] = new
                    log.append(f"patched {name} @{pa:#x}: {why}")

            d = APP if ftype == 0x09 else BIN
            os.makedirs(os.path.join(d, name), exist_ok=True)
            open(os.path.join(d, name, f"{name}.efi"), "wb").write(bytes(data))
            open(os.path.join(d, name, f"{name}.inf"), "w", encoding="utf-8").write(
                INF_TMPL.format(name=name, guid=guid, mtype=mtype))
            written.append((name, mtype, str(guid), len(data)))

# de-duplicate (Ebl shows up twice)
seen, uniq = set(), []
for w in written:
    if w[0] in seen:
        continue
    seen.add(w[0])
    uniq.append(w)

with open(os.path.join(ROOT, "BINARIES.txt"), "w", encoding="utf-8") as f:
    for name, mtype, guid, size in sorted(uniq):
        f.write(f"{name:32s} {mtype:16s} {guid}  {size:#08x}\n")

print(f"{len(uniq)} modules written to {ROOT}")
for line in log:
    print(" ", line)
