#!/usr/bin/env python3
"""Build a minimal arm64e Mach-O dylib that exports the two symbols libobjc dlsyms.

libobjc's loadTrampolines() (dyld_shared_cache_arm64e.01, libobjc.A.dylib
+0x20ba8) does

    h = dlopen("/usr/lib/libobjc-trampolines.dylib", 0x106);
    if (!h) _objc_fatal("couldn't dlopen libobjc-trampolines.dylib: %s", ...)
    dlsym(h, "_objc_blockTrampolineImpl")   // fatal "couldn't dlsym %s" if NULL
    dlsym(h, "_objc_blockTrampolineStart")  // same

so every process on this port dies at startup (OS_REASON_OBJC, namespace 8
code 0x1) unless that file exists and exports both names.  There is no Mach-O
linker on this host, so the dylib is emitted by hand: header, two segments, an
export trie, an empty chained-fixups blob and an ad-hoc CodeDirectory whose page
hashes are computed here (the kernel's AMFI stand-in wants CS_ADHOC|CS_SIGNED).

usage: mkdylib_tramp.py OUT
"""
import hashlib
import struct
import sys

MH_MAGIC_64 = 0xFEEDFACF
CPU_TYPE_ARM64 = 0x0100000C
CPU_SUBTYPE_ARM64E = 0x80000002      # ARM64E | CPU_SUBTYPE_LIB64
MH_DYLIB = 6
MH_NOUNDEFS = 0x1
MH_DYLDLINK = 0x4
MH_TWOLEVEL = 0x80

LC_SEGMENT_64 = 0x19
LC_ID_DYLIB = 0xD
LC_DYLD_EXPORTS_TRIE = 0x80000033
LC_DYLD_CHAINED_FIXUPS = 0x80000034
LC_CODE_SIGNATURE = 0x1D
LC_BUILD_VERSION = 0x32
LC_UUID = 0x1B
UUID_BYTES = bytes.fromhex('F3A1C0DE5B7E4C2A9D3F17E6B84A5C29')

CS_ADHOC = 0x2
CS_SIGNED = 0x1
CSMAGIC_EMBEDDED_SIGNATURE = 0xFADE0CC0
CSMAGIC_CODEDIRECTORY = 0xFADE0C02
CSSLOT_CODEDIRECTORY = 0

PAGE = 0x1000
TEXT_FILESIZE = 0x4000
CODE_OFF = 0x1000
IMPL_OFF = CODE_OFF               # _objc_blockTrampolineImpl
START_OFF = CODE_OFF + 0x20       # _objc_blockTrampolineStart
IDENT = b'libobjc-trampolines.dylib'
INSTALL = b'/usr/lib/libobjc-trampolines.dylib'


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
    """Trie with the shared prefix _objc_blockTrampoline splitting into Impl/Start.

    node  = ULEB(terminalSize) [flags-ULEB address-ULEB] U8(childCount)
            (edge NUL childOffset-ULEB)*
    """
    prefix = b'_objc_blockTrampoline'

    def leaf(addr):
        term = uleb(0) + uleb(addr)          # flags = 0 (regular export), address
        return uleb(len(term)) + term + b'\x00'

    leaf_impl = leaf(impl)
    leaf_start = leaf(start)
    # layout: root at 0, then mid, then the two leaves
    r = len(uleb(0)) + 1 + len(prefix) + 1 + 1
    for _ in range(8):
        mid_off = r
        m = (len(uleb(0)) + 1 + 5 + len(uleb(mid_off + 0)) + 6 + 1)
        # recompute with real leaf offsets
        li = mid_off + m
        ls = li + len(leaf_impl)
        m = (len(uleb(0)) + 1 + 5 + len(uleb(li)) + 6 + len(uleb(ls)))
        li = mid_off + m
        ls = li + len(leaf_impl)
        m = (len(uleb(0)) + 1 + 5 + len(uleb(li)) + 6 + len(uleb(ls)))
        r = len(uleb(0)) + 1 + len(prefix) + 1 + len(uleb(mid_off))
    mid_off = r
    li = mid_off + m
    ls = li + len(leaf_impl)
    root = uleb(0) + bytes([1]) + prefix + b'\x00' + uleb(mid_off)
    mid = (uleb(0) + bytes([2]) + b'Impl\x00' + uleb(li) +
           b'Start\x00' + uleb(ls))
    assert len(root) == r, (len(root), r)
    assert len(mid) == m, (len(mid), m)
    return root + mid + leaf_impl + leaf_start


def segment(name, vmaddr, vmsize, fileoff, filesize, prot):
    return struct.pack('<II16sQQQQiiII', LC_SEGMENT_64, 72, name, vmaddr,
                       vmsize, fileoff, filesize, prot, prot, 0, 0)


def code_bytes():
    code = bytearray(b'\x00' * 0x100)
    # _objc_blockTrampolineImpl: mov w0,#0 ; ret
    struct.pack_into('<II', code, 0x0, 0x52800000, 0xd65F03C0)
    # _objc_blockTrampolineStart: nop ; ret
    struct.pack_into('<II', code, 0x20, 0xD503201F, 0xD65F03C0)
    return bytes(code)


def build():
    trie = export_trie(IMPL_OFF, START_OFF)
    # empty chained fixups: header + starts_in_image with seg_count 1, no starts
    fixups = struct.pack('<7I', 0, 28, 36, 36, 0, 3, 0) + struct.pack('<II', 1, 0)

    linkedit_off = TEXT_FILESIZE
    trie_off = linkedit_off
    fixups_off = trie_off + len(trie)
    fixups_off = (fixups_off + 15) & ~15
    linkedit_size = fixups_off + len(fixups) - linkedit_off
    sig_off = (linkedit_off + linkedit_size + 15) & ~15

    idcmdsize = (24 + len(INSTALL) + 1 + 7) & ~7
    idcmd = struct.pack('<IIIIII', LC_ID_DYLIB, idcmdsize, 24, 2, 0x10000, 0x10000)
    idcmd += INSTALL + b'\0' * (idcmdsize - 24 - len(INSTALL))

    build_version = struct.pack('<IIIIII', LC_BUILD_VERSION, 24, 2, 0x00100000,
                                0x00100000, 0)

    text_seg = segment(b'__TEXT', 0, TEXT_FILESIZE, 0, TEXT_FILESIZE, 5)
    link_seg = segment(b'__LINKEDIT', TEXT_FILESIZE, PAGE,
                       TEXT_FILESIZE, sig_off + 0x1000 - TEXT_FILESIZE, 1)
    exports_cmd = struct.pack('<IIII', LC_DYLD_EXPORTS_TRIE, 16, trie_off, len(trie))
    fixups_cmd = struct.pack('<IIII', LC_DYLD_CHAINED_FIXUPS, 16, fixups_off, len(fixups))
    uuid_cmd = struct.pack('<II16s', LC_UUID, 24, UUID_BYTES)
    sig_cmd_placeholder = struct.pack('<IIII', LC_CODE_SIGNATURE, 16, 0, 0)

    cmds = (text_seg + link_seg + idcmd + exports_cmd + fixups_cmd + build_version
            + uuid_cmd + sig_cmd_placeholder)
    hdr_size = 32 + len(cmds)
    assert hdr_size <= CODE_OFF, hdr_size

    buf = bytearray(TEXT_FILESIZE + PAGE)
    header = struct.pack('<IIIIIIII', MH_MAGIC_64, CPU_TYPE_ARM64, CPU_SUBTYPE_ARM64E,
                         MH_DYLIB, 8, len(cmds), MH_NOUNDEFS | MH_DYLDLINK | MH_TWOLEVEL, 0)
    buf[0:32] = header
    buf[32:32 + len(cmds)] = cmds
    buf[CODE_OFF:CODE_OFF + 0x100] = code_bytes()
    buf[trie_off:trie_off + len(trie)] = trie
    buf[fixups_off:fixups_off + len(fixups)] = fixups

    # grow to the signature, then sign
    del buf[sig_off:]
    cd = make_codedirectory(bytes(buf), sig_off)
    blob = struct.pack('>IIIII', CSMAGIC_EMBEDDED_SIGNATURE, 20 + len(cd), 1,
                       CSSLOT_CODEDIRECTORY, 20) + cd
    buf += blob
    # fix __LINKEDIT vmsize/filesize to the real end of file
    link_base = 32 + len(text_seg)
    link_size = len(buf) - TEXT_FILESIZE
    struct.pack_into('<Q', buf, link_base + 32, (link_size + PAGE - 1) // PAGE * PAGE)
    struct.pack_into('<Q', buf, link_base + 48, link_size)
    # patch LC_CODE_SIGNATURE
    at = (32 + len(text_seg) + len(link_seg) + len(idcmd) + len(exports_cmd)
          + len(fixups_cmd) + len(build_version) + len(uuid_cmd))
    struct.pack_into('<IIII', buf, at, LC_CODE_SIGNATURE, 16, sig_off, len(blob))
    assert struct.unpack_from('<I', buf, at)[0] == LC_CODE_SIGNATURE
    return bytes(buf)


def make_codedirectory(code, limit):
    header_len = 0x58
    ident = IDENT + b'\0'
    hashoff = header_len + len(ident)
    hashoff = (hashoff + 15) & ~15
    slots = (limit + PAGE - 1) // PAGE
    cd_len = hashoff + slots * 32
    cd_len = (cd_len + 15) & ~15
    cd = bytearray(cd_len)
    struct.pack_into('>II', cd, 0, CSMAGIC_CODEDIRECTORY, cd_len)
    struct.pack_into('>I', cd, 0x08, 0x20400)          # version
    struct.pack_into('>I', cd, 0x0C, CS_ADHOC | CS_SIGNED)
    struct.pack_into('>I', cd, 0x10, hashoff)
    struct.pack_into('>I', cd, 0x14, header_len)       # identOffset
    struct.pack_into('>I', cd, 0x18, 0)                # nSpecialSlots
    struct.pack_into('>I', cd, 0x1C, slots)
    struct.pack_into('>I', cd, 0x20, limit)            # codeLimit
    cd[0x24] = 32                                      # hashSize
    cd[0x25] = 2                                       # sha256
    cd[0x26] = 0                                       # platform
    cd[0x27] = 12                                      # pageSize log2
    cd[header_len:header_len + len(ident)] = ident
    struct.pack_into('>Q', cd, 0x38, limit)            # codeLimit64
    struct.pack_into('>Q', cd, 0x40, 0)                # execSegBase
    struct.pack_into('>Q', cd, 0x48, TEXT_FILESIZE)
    struct.pack_into('>Q', cd, 0x50, 0)                # execSegFlags
    for i in range(slots):
        chunk = code[i * PAGE:min((i + 1) * PAGE, limit)]
        if not chunk:
            break
        cd[hashoff + i * 32:hashoff + i * 32 + 32] = hashlib.sha256(chunk).digest()
    return bytes(cd)


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    data = build()
    open(argv[1], 'wb').write(data)
    print('%s: %d bytes, impl@0x%x start@0x%x' % (argv[1], len(data), IMPL_OFF, START_OFF))


if __name__ == '__main__':
    main(sys.argv)
