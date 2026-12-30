#!/bin/bash
# var52f: host-only execution of the reference loader with no device handles.
set -euo pipefail
cd "$(dirname "$0")/.."
ref=/mnt/d/ios/work/ref-ace5-lab/xnu/files/bsd/dev
fw="$HOME/manet-build/var52f/fw"
(
    cd "$ref"
    sha256sum -c <<'EOF'
114d2e8bdb2984ecb160cc4b2fb41ecd51b9ccdc3e95207256edbdac3c6dc94b  giulia_gmu_memory.h
dadbd082002bc9503d12a74524eb45e0dabe61748b8433d21260a11bf354904b  giulia_gmu_fw.h
5b6f1a856aab393175abd809d6394706e2c574767da3e6485a84b4fae1ea597b  giulia_zap_fw.h
EOF
)
(
    cd "$fw"
    sha256sum -c <<'EOF'
9685f62c42543befcaee68d25355e16bf55cdb0d573bddcc9f6633f59eec3f72  gmu_gen70900.bin
8e2c5ce74140de7e161f14654b44de999855bce01b690fdd18c3358a73498cd1  gen70900_sqe.fw
25237c161d727b8ea92b4beb837a31651b44ea78bfc34d95672af8f346a45825  gen70900_aqe.fw
cea0a3de70e78bedecbeed4f0c7524f53c26134b739e92eab9a276e5d953b07a  gen70900_zap.mbn
EOF
)
tmp=$(mktemp -d)
trap 'rm -f "$tmp/stage.h" "$tmp/check"; rmdir "$tmp"' EXIT
# Omit Darwin-only headers and ARM cache maintenance. Allocation, MMIO,
# logging and the RAM image reader are replaced by the host shims.
sed -e '/^#include <mach\//d' -e '/^#include <vm\//d' \
    -e '/^static void a750_flush(/,/^}/d' "$ref/giulia_gmu_memory.h" > "$tmp/stage.h"
gcc -std=c11 -Wall -Wextra -Werror -O1 -g -fsanitize=address,undefined \
    -fno-omit-frame-pointer -I"$tmp" -I"$ref" tools/manet-gmu-stage.c -o "$tmp/check"
"$tmp/check" "$fw/gmu_gen70900.bin" "$fw/gen70900_zap.mbn"
