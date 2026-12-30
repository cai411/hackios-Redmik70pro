#!/usr/bin/env python3
"""Emit a real /usr/lib/libobjc-trampolines.dylib (trampoline table + impl, arm64e).

Layout forced by two dyld rules on this port:

* ``__TEXT`` must be the first segment and its file offset must be zero
  (dyld rejects anything else with "__TEXT segment fileoffset is not zero").
* libobjc copies ``getsegmentdata(header, "__TEXT")`` (address + size) into a
  per-process block and hands out ``block + 0x4000 + index*8``, so the stub
  table has to sit at ``__TEXT + 0x4000`` 鈥?i.e. in the second 16 KB page.

    file 0x0000  mach header + load commands        (__TEXT + 0x0000)
    file 0x4000  0x800 stubs, 8 bytes each          (__TEXT + 0x4000)
                 adr x9, .   ;  b impl
    file 0x8000  shared implementation              (__TEXT + 0x8000)
    file 0xC000  __LINKEDIT: export trie, signature

Trampoline handed out by libobjc is ``block + 0x8000 + index*8`` and the block
descriptor lives at ``block + index*8`` (see 0x180424eec ``add x17, x8, #8,
lsl #12``), while __TEXT itself is remapped at ``block + 0x4000``.  A stub at
``block + 0x8000`` is therefore ``__TEXT + 0x4000``, and its slot is exactly
0x8000 bytes below it.

Exports: ``_objc_blockTrampolineImpl = 0x4000`` and
``_objc_blockTrampolineStart = 0x4020``.  libobjc checks
``(Start - Impl) >> 3 <= index <= 0x7ff`` (0x180424eb4/ec4), so making the
delta 4 slots (0x20) matches the 4-qword block header (next, newest, index
cursor, remap base) and keeps the slot array free of the header.

usage: mk_tramp_dylib.py OUT
"""
import hashlib
import struct
import sys

MH_MAGIC_64 = 0xFEEDFACF
CPU_TYPE_ARM64 = 0x0100000C
CPU_SUBTYPE_ARM64E = 0x80000002
MH_DYLIB = 6
MH_NOUNDEFS = 0x1
MH_DYLDLINK = 0x4
MH_TWOLEVEL = 0x80

LC_SEGMENT_64 = 0x19
LC_LOAD_DYLIB = 0xC
LC_ID_DYLIB = 0xD
LC_DYLD_EXPORTS_TRIE = 0x80000033
LC_CODE_SIGNATURE = 0x1D
LC_BUILD_VERSION = 0x32
LC_UUID = 0x1B

UUID_BYTES = bytes.fromhex('7C4B21A9E3D64F0E8A51B2C7D90F3E64')
CS_ADHOC = 0x2
CSMAGIC_EMBEDDED_SIGNATURE = 0xFADE0CC0
CSMAGIC_CODEDIRECTORY = 0xFADE0C02
CSSLOT_CODEDIRECTORY = 0

PAGE = 0x1000
TEXT_VA = 0x0                              # keep __TEXT at 0 like every Apple dylib
TABLE_OFF = 0x4000
NSLOTS = 0x800
IMPL_OFF = TABLE_OFF + NSLOTS * 8          # 0x8000
IMPL_VA = TEXT_VA + IMPL_OFF               # 0xC000
TABLE_VA = TEXT_VA + TABLE_OFF             # 0x8000
TEXT_VMSIZE = 0xC000
LINKEDIT_OFF = TEXT_VMSIZE
IDENT = b'libobjc-trampolines.dylib'
INSTALL = b'/usr/lib/libobjc-trampolines.dylib'
LIB_SYSTEM = b'/usr/lib/libSystem.B.dylib'


def uleb(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def export_trie(impl, start):
    prefix = b'_objc_blockTrampoline'

    def leaf(addr):
        term = uleb(0) + uleb(addr)
        return uleb(len(term)) + term + b'\x00'

    leaf_impl = leaf(impl)
    leaf_start = leaf(start)
    r = len(uleb(0)) + 1 + len(prefix) + 1 + 1
    m = 0
    for _ in range(8):
        mid_off = r
        m = len(uleb(0)) + 1 + 5 + 1 + 6 + 1
        li = mid_off + m
        ls = li + len(leaf_impl)
        m = (len(uleb(0)) + 1 + 5 + len(uleb(li)) + 6 + len(uleb(ls)))
        li = mid_off + m
        ls = li + len(leaf_impl)
        r = len(uleb(0)) + 1 + len(prefix) + 1 + len(uleb(mid_off))
    mid_off = r
    li = mid_off + m
    ls = li + len(leaf_impl)
    root = uleb(0) + bytes([1]) + prefix + b'\x00' + uleb(mid_off)
    mid = (uleb(0) + bytes([2]) + b'Impl\x00' + uleb(li) +
           b'Start\x00' + uleb(ls))
    assert len(root) == r
    return root + mid + leaf_impl + leaf_start


def segment(name, vmaddr, vmsize, fileoff, filesize, prot, maxprot=7):
    return struct.pack('<II16sQQQQiiII', LC_SEGMENT_64, 72, name, vmaddr,
                       vmsize, fileoff, filesize, maxprot, prot, 0, 0)


def dylib_cmd(cmd, path):
    size = (24 + len(path) + 1 + 7) & ~7
    out = struct.pack('<IIIIII', cmd, size, 24, 2, 0x10000, 0x10000)
    return out + path + b'\0' * (size - 24 - len(path))


def stub(i):
    stub_va = TABLE_VA + i * 8
    adr = 0x10000009                       # adr x9, .
    d = IMPL_VA - (stub_va + 4)
    br = 0x14000000 | ((d >> 2) & 0x3FFFFFF)
    return struct.pack('<II', adr, br)


def impl_words():
    return [
        0xD1402129,   # sub  x9, x9, #0x8000      slot address (stub - 0x8000)
        0xF940012B,   # ldr  x11, [x9]            block copy
        0xF940096C,   # ldr  x12, [x11, #0x10]    invoke (Block_layout + 0x10)
        0xAA0003E1,   # mov  x1, x0               self   (x0 was the first method arg)
        0xAA0B03E0,   # mov  x0, x11              block
        0xD61F0180,   # br   x12
    ]


def body_bytes():
    buf = bytearray(LINKEDIT_OFF)
    for i in range(NSLOTS):
        buf[TABLE_OFF + i * 8:TABLE_OFF + i * 8 + 8] = stub(i)
    off = IMPL_OFF
    for w in impl_words():
        struct.pack_into('<I', buf, off, w)
        off += 4
    return bytes(buf)


def make_codedirectory(code, limit):
    header_len = 0x58
    ident = IDENT + b'\0'
    hashoff = (header_len + len(ident) + 15) & ~15
    slots = (limit + PAGE - 1) // PAGE
    cd_len = (hashoff + slots * 32 + 15) & ~15
    cd = bytearray(cd_len)
    struct.pack_into('>II', cd, 0, CSMAGIC_CODEDIRECTORY, cd_len)
    struct.pack_into('>I', cd, 0x08, 0x20400)
    struct.pack_into('>I', cd, 0x0C, CS_ADHOC)
    struct.pack_into('>I', cd, 0x10, hashoff)
    struct.pack_into('>I', cd, 0x14, header_len)
    struct.pack_into('>I', cd, 0x18, 0)
    struct.pack_into('>I', cd, 0x1C, slots)
    struct.pack_into('>I', cd, 0x20, limit)
    cd[0x24] = 32
    cd[0x25] = 2
    cd[0x26] = 0
    cd[0x27] = 12
    cd[header_len:header_len + len(ident)] = ident
    struct.pack_into('>Q', cd, 0x38, limit)
    struct.pack_into('>Q', cd, 0x40, TEXT_VA)
    struct.pack_into('>Q', cd, 0x48, TEXT_VMSIZE)
    for i in range(slots):
        chunk = code[i * PAGE:min((i + 1) * PAGE, limit)]
        if not chunk:
            break
        cd[hashoff + i * 32:hashoff + i * 32 + 32] = hashlib.sha256(chunk).digest()
    return bytes(cd)


def cd_size(limit):
    header_len = 0x58
    ident = IDENT + b'\0'
    hashoff = (header_len + len(ident) + 15) & ~15
    slots = (limit + PAGE - 1) // PAGE
    return (hashoff + slots * 32 + 15) & ~15


def build():
    trie = export_trie(TABLE_VA, TABLE_VA + 0x20)
    trie_off = LINKEDIT_OFF
    sig_off = (trie_off + len(trie) + 15) & ~15
    total = sig_off + 20 + cd_size(sig_off)

    cmds = b''
    cmds += segment(b'__TEXT', TEXT_VA, TEXT_VMSIZE, 0, TEXT_VMSIZE, 5)
    cmds += segment(b'__LINKEDIT', TEXT_VA + TEXT_VMSIZE, PAGE, LINKEDIT_OFF,
                    total - LINKEDIT_OFF, 1, 1)
    cmds += dylib_cmd(LC_ID_DYLIB, INSTALL)
    cmds += dylib_cmd(LC_LOAD_DYLIB, LIB_SYSTEM)
    cmds += struct.pack('<IIII', LC_DYLD_EXPORTS_TRIE, 16, trie_off, len(trie))
    cmds += struct.pack('<IIIII I', LC_BUILD_VERSION, 24, 2, 0x00100000, 0x00100000, 0)[:24]
    cmds += struct.pack('<II16s', LC_UUID, 24, UUID_BYTES)
    # LC_CODE_SIGNATURE is itself part of page zero. Finalize it before hashing.
    cmds += struct.pack('<IIII', LC_CODE_SIGNATURE, 16, sig_off, total - sig_off)

    hdr = struct.pack('<IIIIIIII', MH_MAGIC_64, CPU_TYPE_ARM64, CPU_SUBTYPE_ARM64E,
                      MH_DYLIB, 8, len(cmds),
                      MH_NOUNDEFS | MH_DYLDLINK | MH_TWOLEVEL, 0)
    assert 32 + len(cmds) < TABLE_OFF, 'load commands overflow the first page'

    buf = bytearray(body_bytes())
    buf[0:32] = hdr
    buf[32:32 + len(cmds)] = cmds
    buf[trie_off:trie_off + len(trie)] = trie
    buf += b'\0' * (sig_off - len(buf))

    cd = make_codedirectory(bytes(buf), sig_off)
    blob = struct.pack('>IIIII', CSMAGIC_EMBEDDED_SIGNATURE, 20 + len(cd), 1,
                       CSSLOT_CODEDIRECTORY, 20) + cd
    if len(blob) != total - sig_off:
        raise ValueError('Code signature length changed after hashing')
    buf += blob
    return bytes(buf)


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    data = build()
    with open(argv[1], 'wb') as f:
        f.write(data)
    print('%s: %d bytes, table@0x%x impl@0x%x' % (argv[1], len(data), TABLE_OFF, IMPL_OFF))


if __name__ == '__main__':
    main(sys.argv)

