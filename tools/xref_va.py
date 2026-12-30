"""Find code references to VAs inside one dyld cache image.

usage: xref_va.py IMAGE_TEXT_START IMAGE_TEXT_END TARGET_VA [TARGET_VA ...]
Reports every adrp(+add) pair whose computed address equals a target, with
the enclosing function start (nearest pacibsp / stp x29,x30 prologue).
"""
import struct, os, sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from capstone.arm64 import ARM64_OP_REG, ARM64_OP_IMM

D = r"D:\ios\work\image-tree-prune-lcl-candidate\System\Library\Caches\com.apple.dyld"


def maps():
    out = []
    for name in [None] + ['.%02d' % i for i in range(1, 40)]:
        p = os.path.join(D, 'dyld_shared_cache_arm64e' + (name or ''))
        if not os.path.isfile(p):
            continue
        with open(p, 'rb') as f:
            head = f.read(0x40)
        if head[:7] != b'dyld_v1':
            continue
        moff, mcnt = struct.unpack_from('<II', head, 0x10)
        if not moff or not mcnt:
            continue
        with open(p, 'rb') as f:
            f.seek(moff)
            raw = f.read(mcnt * 32)
        for i in range(mcnt):
            a, s, fo, mp, ip = struct.unpack_from('<QQQII', raw, i * 32)
            if s:
                out.append((a, s, fo, ip, p))
    return out


MAPS = maps()


def read_va(va, n):
    for a, s, fo, ip, p in MAPS:
        if a <= va < a + s:
            with open(p, 'rb') as f:
                f.seek(fo + (va - a))
                return f.read(min(n, a + s - va))
    return None


def main():
    start = int(sys.argv[1], 16)
    end = int(sys.argv[2], 16)
    targets = [int(a, 16) for a in sys.argv[3:]]
    blob = read_va(start, end - start)
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    md.detail = True
    pending = {}
    last_fn = {}
    fn = start
    insns = []
    for off in range(0, len(blob) - 3, 4):
        got = list(md.disasm(blob[off:off + 4], start + off))
        if got:
            insns.append(got[0])
    for ins in insns:
        m = ins.mnemonic
        if m == 'pacibsp' or (m == 'sub' and ins.op_str.startswith('sp, sp,')) \
                or (m == 'stp' and 'x29' in ins.op_str and 'x30' in ins.op_str):
            fn = ins.address
            last_fn[ins.address] = fn
        if m == 'adrp' and len(ins.operands) == 2 and ins.operands[0].type == ARM64_OP_REG:
            pending[ins.reg_name(ins.operands[0].reg)] = (ins.operands[1].imm, ins.address)
        elif m in ('add', 'ldr', 'str', 'addg') and ins.operands:
            base = ins.reg_name(ins.operands[0].reg) if ins.operands[0].type == ARM64_OP_REG else None
            src = ins.reg_name(ins.operands[1].reg) if len(ins.operands) > 1 and ins.operands[1].type == ARM64_OP_REG else None
            key = src if m == 'add' else base
            if key in pending:
                page, at = pending[key]
                off = 0
                if len(ins.operands) > 2 and ins.operands[2].type == ARM64_OP_IMM:
                    off = ins.operands[2].imm
                va = page + off
                if va in targets or any(t <= va < t + 0x100 for t in targets):
                    print('0x%x  %-6s %-28s -> 0x%x  (fn 0x%x +0x%x)' %
                          (ins.address, m, ins.op_str, va, fn, ins.address - fn))
    return 0


if __name__ == '__main__':
    sys.exit(main())
