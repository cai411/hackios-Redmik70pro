#!/bin/bash
# Offline regression for the same allocation and release functions as XNU.
set -euo pipefail
cd "$(dirname "$0")/.."
variant=${1:-var52q}
case "$variant" in var52q|var52r|var52s|var52t|var52u|var52w) ;; *) exit 2 ;; esac
out=$(mktemp -d "$HOME/manet-build/$variant-host.XXXXXXXX")
echo "Host build: $out"
python3 -B tools/manet-gmu-embed.py "$HOME/manet-build/var52f/fw/gmu_gen70900.bin" "$out/manet_gmu_file.h"
cp tools/manet-a750-stage.h "$out/manet_a750_stage.h"
flags=(-std=c11 -Wall -Wextra -Werror -I"$out" -DMANET_STAGE_TEST -DMANET_CB2_RO -DMANET_RESOURCE_TEST)
if [[ "$variant" == var52r || "$variant" == var52s || "$variant" == var52t || "$variant" == var52u || "$variant" == var52w ]]; then
    flags+=(-DMANET_GUARD_TEST -DMANET_CB2_SIMPLE -DMANET_CB2_FIELDS)
fi
if [[ "$variant" == var52s || "$variant" == var52t || "$variant" == var52u || "$variant" == var52w ]]; then
    flags+=(-DMANET_HFI_PRIVATE)
    if [[ "$variant" == var52w ]]; then flags+=(-DMANET_GBIF_TIMED); fi
    if [[ "$variant" == var52u || "$variant" == var52w ]]; then flags+=(-DMANET_GBIF_RO); fi
    if [[ "$variant" == var52t || "$variant" == var52u || "$variant" == var52w ]]; then flags+=(-DMANET_LOOP_TEST); fi
    cc -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all "${flags[@]}" tools/manet-a750-hfi-test.c -o "$out/hfi"
    "$out/hfi" > "$out/hfi.bin"
    PYTHONPATH=tools python3 -B - "$out/hfi.bin" <<'PY'
from pathlib import Path
from manet_hfi_audit import check_image, queue_image
import sys
buf = Path(sys.argv[1]).read_bytes()
if check_image(buf, 17) != 3248 or buf != queue_image(17):
    raise SystemExit("Private HFI image mismatch")
print("17 queues: C and Python agree on all 73728 bytes")
PY
fi
cc -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all "${flags[@]}" tools/manet-a750-map-test.c -o "$out/check"
"$out/check" | tee "$out/report"
clang-21 -O2 "${flags[@]}" tools/manet-a750-map-test.c -o "$out/check-opt"
"$out/check-opt" > "$out/report-opt"
cmp "$out/report" "$out/report-opt"
echo "Optimized Clang and sanitized builds agree"
