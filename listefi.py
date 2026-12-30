import os, struct, uuid

def sections(buf, start, end):
    p = start
    while p + 4 <= end:
        ssz = int.from_bytes(buf[p:p+3], "little")
        stype = buf[p+3]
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

os.makedirs("uefi-files", exist_ok=True)
rows = []
for idx in (0, 1):
    buf = open(f"inner_{idx}.fv", "rb").read()
    for fv_off, fv_len in find_fvs(buf):
        for off, size, ftype in ffs_files(buf, fv_off, fv_len):
            gu = buf[off:off+16]
            label, pe = None, None
            for stype, so, ssz in sections(buf, off + 24, off + size):
                if stype == 0x15:
                    label = buf[so+4:so+ssz].decode("utf-16-le", "ignore").rstrip("\x00")
                elif stype == 0x10:
                    pe = (so + 4, ssz - 4)
            if not pe:
                continue
            name = label or str(uuid.UUID(bytes_le=gu))[:8]
            data = buf[pe[0]:pe[0]+pe[1]]
            fn = f"uefi-files/{name}.efi"
            open(fn, "wb").write(data)
            rows.append((idx, ftype, name, pe[0], pe[1]))

rows.sort(key=lambda r: r[2].lower())
with open("uefi-files/INDEX.txt", "w", encoding="utf-8") as f:
    for idx, ftype, name, po, ps in rows:
        f.write(f"{name:40s} type={ftype:#04x} size={ps:#08x}\n")
print(f"{len(rows)} PE32 images extracted")
for idx, ftype, name, po, ps in rows:
    if any(k in name for k in ("Clock", "Spmi", "SPMI", "Pmic", "UFS", "Ufs", "Display", "Dsi", "Touch", "Usb")):
        print(f"  {name:32s} type={ftype:#04x} size={ps:#08x}")
