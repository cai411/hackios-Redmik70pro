"""Build only the MANET_RAMFS_PRIVATE experiment for the pinned HakiOS development kernel.

The Windows host has the linked, unsigned development build but no XNU link
environment. Rebuild the two flag constants with clang. Refuse all other
inputs, including other versions of HakiOS. Never write to the input file.
"""
import hashlib
from pathlib import Path
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASE = "5555f237f9b9c541b48e4017675b65cf272acb9031655fa785e5d64287ee60e9"
ALLOC = 0x704A20  # _ramfs_page_alloc in this build only
# osfmk/vm/vm_kern_xnu.h, xnu-12377.121.6
KMA_PAGEABLE, KMA_DATA_SHARED = 0x40, 0x10000
KMA_ZERO, KMA_DATA, KMA_NOPAGEWAIT = 0x80, 0x8000, 2


def constants():
    text = ".text\n"
    for flags in (KMA_DATA_SHARED | KMA_PAGEABLE, KMA_DATA | KMA_ZERO):
        for reg in ("w21", "w8"):
            text += f"movz {reg}, #{flags & 65535}\nmovk {reg}, #{flags >> 16}, lsl #16\n"
    with tempfile.TemporaryDirectory(dir=ROOT / "dist") as tmp:
        obj = Path(tmp) / "ramfs.o"
        subprocess.run(["clang", "-target", "arm64-apple-darwin", "-x", "assembler",
                        "-c", "-", "-o", obj], input=text.encode(), check=True)
        data = obj.read_bytes()
    # A single Mach-O __text section with eight instructions and no relocations.
    if struct.unpack_from("<II", data) != (0xfeedfacf, 0x100000c):
        raise ValueError("Expected arm64 object")
    pos = 32
    for _ in range(struct.unpack_from("<I", data, 16)[0]):
        cmd, length = struct.unpack_from("<II", data, pos)
        if cmd == 0x19:
            sec = pos + 72
            size, off = struct.unpack_from("<QI", data, sec + 40)
            if (data[sec:sec+7] == b"__text\0" and size == 32
                    and struct.unpack_from("<I", data, sec+60)[0] == 0):
                return struct.unpack_from("<8I", data, off)
        pos += length
    raise ValueError("Unexpected assembly output")


def private_slabs(kernel):
    if hashlib.sha256(kernel).hexdigest() != BASE:
        raise ValueError("Not the pinned manet development kernel")
    src = (ROOT / "hk/fs/ramfs/ramfs.c").read_text(encoding="utf8")
    if "RAMFS_SLAB_FLAGS        (KMA_DATA | KMA_ZERO)" not in src:
        raise ValueError("RAMFS source and diagnostic differ")
    result = bytearray(kernel)
    words = constants()
    for i, delta in enumerate((0x1a0, 0x1b0, 0x1d8, 0x1dc)):
        if struct.unpack_from("<I", kernel, ALLOC+delta)[0] != words[i]:
            raise ValueError("Unexpected RAMFS allocator")
        struct.pack_into("<I", result, ALLOC+delta, words[4+i])
    # The nonblocking path must still OR in KMA_NOPAGEWAIT.
    if result[ALLOC+0x1e0:ALLOC+0x1e4] != bytes.fromhex("15011f32"):
        raise ValueError("Unexpected no-wait instruction")
    return bytes(result)
