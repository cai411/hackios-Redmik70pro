#!/bin/bash
# Run from the workspace root inside WSL.
set -eu
out=$(mktemp)
trap 'rm -f "$out"' EXIT
cc -O2 -std=c11 -D_DEFAULT_SOURCE -DAPFS_TEST_TRANSIENT \
    -Ihk/tools/apfs/host-shim -Ihk/tools/apfs -Ihk/fs/apfs -o "$out" \
    tools/manet-transient.c hk/fs/apfs/apfs_{lib,write,store,zbitmap,deflate}.c -lz -lcrypto -pthread
python3 - "$out" "${1:-dist/var51a-alloc-pagein.csv}" <<'PY'
import csv, subprocess, sys
with open(sys.argv[2], newline="") as f:
    cases = {(r["path"], r["fail_offset"], r["length"]) for r in csv.DictReader(f)
             if r["decmpfs"] == "4"}
assert cases
for case in sorted(cases):
    subprocess.run([sys.argv[1], "tmp/var51a/system.apfs", *case], check=True)
print(len(cases), "unique type 4 requests passed")
PY
