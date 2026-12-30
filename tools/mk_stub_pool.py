"""Install the block-trampoline stub pool (see tools/stub_pool.s).

* tools/stub_pool.o is assembled from tools/stub_pool.s with
  clang --target=arm64-apple-ios16.0 -O2 -c.
* Its __text holds 0x100 identical 0x40-byte stubs followed by the allocator
  replacement (marked by the 0xdead0001 / 0xdead0002 sentinels).
* The stub table is written to dyld_shared_cache_arm64e.15 at STUB_VA, the
  allocator to dyld_shared_cache_arm64e.01 at ALLOC (0x180424ba8).

Run patch_cache_nes.py first: it restores .15 from the pristine backup before
applying the BSUIMappedImageCache NOP, which also clears old stub bytes.

usage: mk_stub_pool.py [--restore]
"""
import os
import shutil
import struct
import subprocess
import sys

CACHE = r'E:\ios-archive\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld'
SUB01 = os.path.join(CACHE, 'dyld_shared_cache_arm64e.01')
SUB15 = os.path.join(CACHE, 'dyld_shared_cache_arm64e.15')
BK01 = r'E:\ios-archive\work\backup\dyld_shared_cache_arm64e.01.orig'
BK15 = r'E:\ios-archive\work\backup\dyld_shared_cache_arm64e.15.orig'

HERE = os.path.dirname(os.path.abspath(__file__))
OBJ = os.path.join(HERE, 'stub_pool.o')
SRC = os.path.join(HERE, 'stub_pool.s')
CLANG = r'C:\msys64\ucrt64\bin\clang.exe'

BASE01 = 0x180400000
BASE15 = 0x1b8400000
ALLOC = 0x180424BA8
ORIG_ALLOC = 0xd503237f          # pacibsp

STUB_VA = 0x1bffc8000
NSLOTS = 0x100
STRIDE = 0x40
TABLE_SIZE = NSLOTS * STRIDE

CALLOC = 0x188138470             # libobjc calloc thunk
BLOCK_COPY = 0x188138000         # _Block_copy thunk
SENTINELS = [0xDEAD0001, 0xDEAD0002]
TARGETS = [CALLOC, BLOCK_COPY]

POOL = 0x1EDD59000               # libobjc's trampoline pool slot ([+0x850])
# sentinel -> (target address, destination register). The assembler refuses
# `adrp` against an absolute constant, so the installer encodes these itself.
ADRP_SENTINELS = {
    0xDEAD0010: (POOL, 12),
    0xDEAD0011: (STUB_VA, 9),
    0xDEAD0012: (POOL, 11),
    0xDEAD0013: (POOL, 11),
    0xDEAD0014: (STUB_VA, 9),
}


def text_section(path):
    """Return the raw bytes of __TEXT,__text out of a thin arm64 Mach-O object."""
    data = open(path, 'rb').read()
    magic, cputype, cpusub, ftype, ncmds, sizeofcmds, flags, _ = struct.unpack_from('<IIIIIIII', data, 0)
    assert magic == 0xFEEDFACF, hex(magic)
    off = 32
    text = None
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from('<II', data, off)
        if cmd == 0x19:  # LC_SEGMENT_64
            nsects = struct.unpack_from('<I', data, off + 64)[0]
            sect = off + 72
            for _ in range(nsects):
                name = data[sect:sect + 16].split(b'\0')[0].decode()
                if name == '__text':
                    size = struct.unpack_from('<Q', data, sect + 40)[0]
                    foff = struct.unpack_from('<I', data, sect + 48)[0]
                    text = data[foff:foff + size]
                sect += 80
        off += cmdsize
    assert text, 'no __text'
    return text


def bl_at(pc, target):
    delta = target - pc
    assert delta % 4 == 0, hex(delta)
    imm = delta >> 2
    assert -(1 << 25) <= imm < (1 << 25), 'bl out of range: %#x' % delta
    return 0x94000000 | (imm & 0x3FFFFFF)


def adrp_at(pc, target, rd):
    """adrp Rd, page(target). PC-relative, so it survives the cache slide."""
    delta = (target & ~0xFFF) - (pc & ~0xFFF)
    assert delta % 0x1000 == 0, hex(delta)
    pages = delta >> 12
    assert -(1 << 20) <= pages < (1 << 20), 'adrp out of range: %#x' % delta
    immlo = pages & 3
    immhi = (pages >> 2) & 0x7FFFF
    return 0x90000000 | (immlo << 29) | (immhi << 5) | (rd & 0x1F)


def assemble():
    subprocess.run([CLANG, '--target=arm64-apple-ios16.0', '-O2', '-c', '-o', OBJ, SRC], check=True)
    return bytearray(text_section(OBJ))


def main():
    if '--restore' in sys.argv:
        shutil.copyfile(BK01, SUB01)
        shutil.copyfile(BK15, SUB15)
        print('restored .01 and .15 from backup')
        return 0

    text = assemble()
    print('__text %d bytes' % len(text))
    # find the allocator by its prologue; everything before it is the 0x100-stub
    # table (0x4000 bytes) plus the shared thunk
    prologue = bytes([0xfd, 0x7b, 0xbe, 0xa9, 0xf3, 0x53, 0x01, 0xa9, 0xf3, 0x03, 0x00, 0xaa])
    alloc_off = text.find(prologue)
    assert alloc_off > 0, 'allocator prologue not found'
    assert alloc_off % 4 == 0 and alloc_off >= (NSLOTS - 1) * STRIDE, hex(alloc_off)
    print('stub table %#x + thunk %#x, allocator at %#x'
          % (TABLE_SIZE, alloc_off - TABLE_SIZE, alloc_off))

    def va_of(idx):
        return STUB_VA + idx if idx < alloc_off else ALLOC + (idx - alloc_off)

    # ---- resolve sentinels ----------------------------------------------
    for i, sent in enumerate(SENTINELS):
        pat = struct.pack('<I', sent)
        idx = text.find(pat)
        if idx < 0:
            raise SystemExit('sentinel %#x not found' % sent)
        pc = va_of(idx)
        word = bl_at(pc, TARGETS[i])
        struct.pack_into('<I', text, idx, word)
        print('sentinel %#x at %#x -> bl %#x (%08x)' % (sent, pc, TARGETS[i], word))
    for sent, (target, rd) in ADRP_SENTINELS.items():
        pat = struct.pack('<I', sent)
        idx = text.find(pat)
        if idx < 0:
            raise SystemExit('sentinel %#x not found' % sent)
        pc = va_of(idx)
        word = adrp_at(pc, target, rd)
        struct.pack_into('<I', text, idx, word)
        print('sentinel %#x at %#x -> adrp x%d, %#x (%08x)' % (sent, pc, rd, target, word))

    table = bytes(text[:alloc_off])
    alloc = bytes(text[alloc_off:])
    print('table+thunk %d bytes, allocator %d bytes' % (len(table), len(alloc)))
    assert len(table) <= TABLE_SIZE, 'thunk does not fit in the 0x8000 window'

    # ---- .15 stub table --------------------------------------------------
    data15 = bytearray(open(SUB15, 'rb').read())
    off15 = STUB_VA - BASE15
    window = data15[off15:off15 + TABLE_SIZE]
    if any(window):
        raise SystemExit('stub window at %#x is not zero-filled (run patch_cache_nes.py first)' % STUB_VA)
    data15[off15:off15 + len(table)] = table
    open(SUB15, 'wb').write(data15)
    print('stub table written: %#x .. %#x (thunk at %#x)'
          % (STUB_VA, STUB_VA + len(table), STUB_VA + TABLE_SIZE))

    # ---- .01 allocator ---------------------------------------------------
    data01 = bytearray(open(SUB01, 'rb').read())
    off01 = ALLOC - BASE01
    cur = struct.unpack_from('<I', data01, off01)[0]
    if cur != ORIG_ALLOC:
        raise SystemExit('allocator site word is %08x, expected %08x (restore .01 first)' % (cur, ORIG_ALLOC))
    data01[off01:off01 + len(alloc)] = alloc
    open(SUB01, 'wb').write(data01)
    print('allocator written at %#x (%d bytes)' % (ALLOC, len(alloc)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
