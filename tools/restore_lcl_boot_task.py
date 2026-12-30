"""Restore the launchd_cache_loader boot-task plist in a launchd.darwin candidate.

The existing experiment contains two deliberate NOPs in the shared-memory setup
path. This script keeps those bytes and replaces only the embedded
launchd_cache_loader dictionary with the saved original dictionary, so the task
runs /usr/libexec/launchd_cache_loader instead of cc_fips_test.

Usage: restore_lcl_boot_task.py ORIGINAL EXPERIMENT OUTPUT
"""
from pathlib import Path
import hashlib
import sys

START = b"\n\t\t<key>launchd_cache_loader</key>"
END = b"\n\t\t<key>MSUEarlyBootTask</key>"
EXPECTED_PROGRAM = b"<string>/usr/libexec/launchd_cache_loader</string>"
FORBIDDEN_PROGRAM = b"<string>/usr/libexec/cc_fips_test</string>"

if len(sys.argv) != 4:
    raise SystemExit(__doc__)

original, experiment, output = map(Path, sys.argv[1:])
orig = original.read_bytes()
exp = experiment.read_bytes()

def block(data: bytes, label: str) -> tuple[int, int, bytes]:
    start = data.find(START)
    end = data.find(END, start + len(START))
    if start < 0 or end < 0:
        raise SystemExit(f"{label}: boot-task markers not found")
    end += len(END)
    return start, end, data[start:end]

os, oe, ob = block(orig, "original")
es, ee, eb = block(exp, "experiment")
if (oe - os) != (ee - es):
    raise SystemExit(f"boot-task block lengths differ: original={oe-os}, experiment={ee-es}")
if EXPECTED_PROGRAM not in ob:
    raise SystemExit("original block does not point to launchd_cache_loader")
if FORBIDDEN_PROGRAM not in eb:
    raise SystemExit("experiment block does not contain the expected old cc_fips_test program")

candidate = bytearray(exp)
candidate[es:ee] = ob
if bytes(candidate[es:ee]) != ob:
    raise SystemExit("replacement verification failed")
if EXPECTED_PROGRAM not in candidate[es:ee] or FORBIDDEN_PROGRAM in candidate[es:ee]:
    raise SystemExit("candidate boot-task program verification failed")

output.parent.mkdir(parents=True, exist_ok=True)
output.write_bytes(candidate)
print(f"original : {original} sha256={hashlib.sha256(orig).hexdigest().upper()}")
print(f"experiment: {experiment} sha256={hashlib.sha256(exp).hexdigest().upper()}")
print(f"output   : {output} sha256={hashlib.sha256(candidate).hexdigest().upper()}")
print(f"block    : file+{es:#x}..{ee:#x} ({ee-es} bytes), restored from original")
print("PASS: Program=/usr/libexec/launchd_cache_loader")
print("PASS: cc_fips_test Program absent from restored task block")
