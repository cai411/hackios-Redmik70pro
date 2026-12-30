#!/usr/bin/env python3
"""Minimal UEFI firmware-volume scanner for Xiaomi uefi_a images.

Walks every _FVH signature, enumerates FFS files, and reports the PE32 image
name (taken from the UI section) plus its offset inside the volume.
"""
import struct
import sys
import uuid

GUID_FFS3 = uuid.UUID("5473C07A-3DCB-4DCA-BD6F-1E9689E7349A")

SEC_PE32 = 0x10
SEC_UI = 0x15
SEC_RAW = 0x19
SEC_GUIDDEF = 0x02
SEC_COMPRESSION = 0x01
SEC_VERSION = 0x14


def guid_str(b):
    return str(uuid.UUID(bytes_le=b))


def sections(buf, start, end, depth=0, out=None):
    """Yield (type, offset, size) of sections between start and end."""
    p = start
    while p + 4 <= end:
        size = int.from_bytes(buf[p:p + 3], "little")
        stype = buf[p + 3]
        if size < 4 or p + size > end:
            break
        yield (stype, p, size, depth)
        p += (size + 3) & ~3


def walk_volume(buf, fv_off, fv_len, results):
    hdr_len = struct.unpack_from("<H", buf, fv_off + 0x30)[0]
    p = fv_off + hdr_len
    end = fv_off + fv_len
    while p + 24 <= end:
        name = buf[p:p + 16]
        ftype = buf[p + 18]
        attr = buf[p + 19]
        size = int.from_bytes(buf[p + 20:p + 23], "little")
        state = buf[p + 23]
        if size == 0xFFFFFF or size < 24 or p + size > end:
            break
        if ftype == 0x00:            # EFI_FV_FILETYPE_FREEFORM padding run
            p = (p + 8 + 7) & ~7
            continue
        if ftype == 0xF0:            # FFS_PAD: real size, skip whole file
            p = (p + size + 7) & ~7
            continue
        # file body = sections
        body = p + 24
        fend = p + size
        label = None
        pe = None
        for stype, so, ssz, _ in sections(buf, body, fend):
            if stype == SEC_UI:
                raw = buf[so + 4:so + ssz]
                label = raw.decode("utf-16-le", "ignore").rstrip("\x00")
            elif stype == SEC_PE32:
                pe = (so + 4, ssz - 4)
        if pe:
            results.append({
                "guid": guid_str(name),
                "ui": label,
                "type": ftype,
                "file_off": p,
                "file_size": size,
                "pe_off": pe[0],
                "pe_size": pe[1],
            })
        p = (p + size + 7) & ~7


def main(path):
    buf = open(path, "rb").read()
    print(f"file: {path}  size: {len(buf):#x}")
    found = 0
    for off in range(0, len(buf) - 0x48, 8):
        if buf[off + 0x28:off + 0x2C] != b"_FVH":
            continue
        fv_len = struct.unpack_from("<Q", buf, off + 0x20)[0]
        if fv_len < 0x48 or off + fv_len > len(buf):
            continue
        found += 1
        print(f"\n=== FV #{found} @ {off:#x}  len {fv_len:#x} ===")
        results = []
        walk_volume(buf, off, fv_len, results)
        print(f"    {len(results)} PE32 files")
        for r in results:
            name = (r["ui"] or "?").replace("\x00", "")
            print(f"    {r['pe_off']:#09x}  {r['file_size']:#07x}  {name:32s} {r['guid']}")
        if found >= 8:
            break
    if not found:
        print("no _FVH signature found")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "uefi_a.img")
