"""Instrument launchd's MRM-cache parse failure to print the received bytes.

At 0x10001ba5c (parse-failure branch) the registers still hold x20 = bytes ptr
and x1 = length. We redirect that branch through a code cave in __TEXT padding
that calls the variadic logger with the existing format string
"launchd.log: open(%s): %d" so the log shows the first bytes and the length.

usage: patch_diag_parse.py FILE [--revert]
"""

import shutil
import struct
import sys

import stubnames

SITE = 0x10001ba5c
SITE_INSNS = 5
RESUME = 0x10001ba70
FMT_VA = 0x1000718a4          # "launchd.log: open(%s): %d"
ERR_FMT = 0x100068ddc         # "Unable to parse MRM cache"
LOGGER = 0x100002e40


def nop():
    return 0xD503201F


def sub_sp(imm):
    return 0xD1000000 | ((imm & 0xFFF) << 10) | (31 << 5) | 31


def add_sp(imm):
    return 0x91000000 | ((imm & 0xFFF) << 10) | (31 << 5) | 31


def stp(rn, rt, rt2, off):
    return 0xA9000000 | (((off // 8) & 0x7F) << 15) | (rt2 << 10) | (rn << 5) | rt


def ldp(rn, rt, rt2, off):
    return 0xA9400000 | (((off // 8) & 0x7F) << 15) | (rt2 << 10) | (rn << 5) | rt


def mov_w(rd, rm):
    return 0x2A0003E0 | (rm << 16) | rd


def str_w(rt, rn, off):
    return 0xB9000000 | (((off // 4) & 0xFFF) << 10) | (rn << 5) | rt


def ldr_w(rt, rn, off):
    return 0xB9400000 | (((off // 4) & 0xFFF) << 10) | (rn << 5) | rt


def adrp(rd, target, pc):
    imm = ((target & ~0xFFF) - (pc & ~0xFFF)) >> 12
    immlo = imm & 3
    immhi = (imm >> 2) & 0x7FFFF
    return 0x90000000 | (immlo << 29) | (immhi << 5) | rd


def add_imm64(rd, rn, imm):
    return 0x91000000 | ((imm & 0xFFF) << 10) | (rn << 5) | rd


def bl(target, pc):
    return 0x94000000 | (((target - pc) >> 2) & 0x3FFFFFF)


def b(target, pc):
    return 0x14000000 | (((target - pc) >> 2) & 0x3FFFFFF)


def find_cave(d, segs, need):
    text = [s for s in segs if s['name'] == '__TEXT'][0]
    start = text['fileoff']
    end = start + text['filesize']
    run_start = None
    for off in range(start + 0x1000, end):
        if d[off] == 0:
            if run_start is None:
                run_start = off
            if off - run_start + 1 >= need + 16:
                aligned = run_start + ((16 - ((text['vmaddr'] + run_start - start) % 16)) % 16)
                if off - aligned + 1 >= need:
                    va = text['vmaddr'] + (aligned - start)
                    return aligned, va
        else:
            run_start = None
    raise SystemExit('no zero cave found')


def main(argv):
    path = argv[1]
    d, segs, _secs, _fix = stubnames.load(path)
    text = [s for s in segs if s['name'] == '__TEXT'][0]

    def voff(va):
        return text['fileoff'] + (va - text['vmaddr'])

    if '--revert' in argv:
        shutil.copyfile(path + '.bak', path)
        print('reverted from %s.bak' % path)
        return

    need = 96
    cave_off, cave_va = find_cave(d, segs, need)
    print('cave file 0x%x va 0x%x' % (cave_off, cave_va))

    ins = []
    pc = [cave_va]

    def emit(word):
        ins.append((pc[0], word))
        pc[0] += 4

    emit(sub_sp(0x30))
    emit(stp(31, 29, 30, 0x10))
    if '--len-only' in argv:
        # hand the format string in as the %s argument so the cache buffer is never dereferenced
        emit(adrp(9, FMT_VA, pc[0]))
        emit(add_imm64(9, 9, FMT_VA & 0xFFF))
        emit(stp(31, 9, 1, 0x00))
    else:
        emit(stp(31, 20, 1, 0x00))
    emit(mov_w(9, 8))
    emit(str_w(9, 31, 0x20))
    emit(adrp(0, FMT_VA, pc[0]))
    emit(add_imm64(0, 0, FMT_VA & 0xFFF))
    emit(0x910003E1)                      # add x1, sp, #0
    emit(bl(LOGGER, pc[0]))
    emit(ldr_w(8, 31, 0x20))
    emit(ldp(31, 29, 30, 0x10))
    emit(add_sp(0x30))
    emit(adrp(1, ERR_FMT, pc[0]))
    emit(add_imm64(1, 1, ERR_FMT & 0xFFF))
    emit(0x11000900)                     # add w0, w8, #2
    emit(b(RESUME, pc[0]))

    cave = b''.join(struct.pack('<I', w) for _pc, w in ins)
    if len(cave) > need:
        raise SystemExit('cave too small')
    print('cave insns %d (%d bytes)' % (len(ins), len(cave)))

    shutil.copyfile(path, path + '.bak')
    buf = bytearray(d)
    buf[cave_off:cave_off + len(cave)] = cave
    site_off = voff(SITE)
    patch = struct.pack('<I', b(cave_va, SITE)) + struct.pack('<I', nop()) * (SITE_INSNS - 1)
    buf[site_off:site_off + len(patch)] = patch
    with open(path, 'wb') as fh:
        fh.write(buf)
    print('patched site 0x%x (%d insn) and cave 0x%x' % (SITE, SITE_INSNS, cave_va))


if __name__ == '__main__':
    main(sys.argv)

