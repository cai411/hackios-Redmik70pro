"""Verify the offline LCL cache-submit candidate without executing it.

Checks the source/candidate hashes, exact four-word patch, branch target, and
byte-for-byte preservation of the cache parsing/mapping/submission tail.
Usage: verify_lcl_cache_submit.py INPUT CANDIDATE
"""
import hashlib
import struct
import sys
from pathlib import Path

BASE = 0x100000000
PATCH = {
    0x100000e24: (0x34002ce0, 0xaa1f03f9),  # mov x25, xzr
    0x100000e28: (0xaa0003f9, 0x52800028),  # mov w8, #1
    0x100000e2c: (0xb90027ff, 0xb90027e8),  # str w8, [sp, #0x24]
    0x100000e30: (0x90000028, 0x1400001b),  # b 0x100000e9c
}
EXPECTED_SOURCE_SHA256 = "0B1BCAEC80E32217F4120181C11269CD0823CC89204A3A4D85B9AD199012F941"
EXPECTED_CANDIDATE_SHA256 = "5582EBA20086713EF153777C08B1364A99011DC759F233CBC4356DF0AB9ED164"
TAIL = 0x100000e9c - BASE


def sha(data):
    return hashlib.sha256(data).hexdigest().upper()


def word(data, va):
    return struct.unpack_from("<I", data, va - BASE)[0]


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    source, candidate = (Path(x).read_bytes() for x in sys.argv[1:])
    sh, ch = sha(source), sha(candidate)
    assert sh == EXPECTED_SOURCE_SHA256, f"unexpected source sha256: {sh}"
    assert ch == EXPECTED_CANDIDATE_SHA256, f"unexpected candidate sha256: {ch}"
    assert len(source) == len(candidate), "candidate length differs from source"
    for va, (old, new) in PATCH.items():
        assert word(source, va) == old, f"source word mismatch at {va:#x}"
        assert word(candidate, va) == new, f"candidate word mismatch at {va:#x}"
    # AArch64 B immediate is signed imm26, scaled by four, from the instruction VA.
    branch = word(candidate, 0x100000e30)
    assert branch >> 26 == 0b000101, f"expected unconditional B at e30, got {branch:#010x}"
    imm26 = branch & 0x03ffffff
    if imm26 & (1 << 25):
        imm26 -= 1 << 26
    target = 0x100000e30 + imm26 * 4
    assert target == 0x100000e9c, f"branch target is {target:#x}, expected e9c"
    assert source[TAIL:] == candidate[TAIL:], "cache-tail bytes changed"
    # The cache-tail still contains the known mach_vm_map and mach_vm_submit callsites.
    for va in (0x1000010e0, 0x100001148, 0x1000011ac):
        assert source[va - BASE:va - BASE + 4] == candidate[va - BASE:va - BASE + 4]
    print("PASS: source and candidate hashes match recorded artifacts")
    print("PASS: four exact words; branch e30 -> e9c")
    print("PASS: cache parse/map/submit tail is byte-identical from e9c onward")
    print(f"source={sh}\ncandidate={ch}\nsize={len(candidate)}")
    print("LIMIT: static byte-level verification only; no runtime Service Cache delivery established")


if __name__ == "__main__":
    main()
