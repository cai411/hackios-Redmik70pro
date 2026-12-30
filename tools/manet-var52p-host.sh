#!/bin/bash
# Run from WSL. All SMMU writes target a process-local array.
set -euo pipefail
cd "$(dirname "$0")/.."
ref=ref/ArmSmmu4K-52m
log=dist/xnu-var52o-fields-container-t51.log
commit=caa70b01196ddc4c19f464076478aece48e1e389
variant=${1:-var52p}
case "$variant" in var52p|var52v) ;; *) exit 2 ;; esac
out=$(mktemp -d "$HOME/manet-build/$variant-host.XXXXXXXX")
echo "Host build: $out"
git -C "$ref" archive "$commit" | tar -x -C "$out"
ref="$out"
python3 -B - "$log" <<'PY'
import hashlib, pathlib, sys
sys.path.insert(0,"tools")
from manet_gpu_log import report
raw=pathlib.Path(sys.argv[1]).read_bytes()
if hashlib.sha256(raw).hexdigest()!="3ab3fab9e9eb34c28f201e51f5712ff34e0821c60566a01709ba927bf189a19d":
    raise SystemExit("Unrecognized capture")
rows=set(report(raw.decode(errors="replace")))
expected={
    "manet-gpu: SMMU IDR0=0x4c017e18 IDR1=0x40000016",
    "manet-gpu: SMMU IDR2=0x5511 SCR0=0x290406 GFSR=0",
    "manet-gpu: CB2 control=0x3ddf671e cbar=0 cba2r=0 roots_zero=0 changed=0 fsr=0 global=0 reset=1",
    "GMU reset, clocks, private firmware and stable probe verified=True",
    *(f"manet-gpu: SMMU slot={i} smr=0 s2cr=0x20000" for i in range(24)),
    *(f"TTBR{i} nonzero groups=11:0,35:12,47:36,63:48" for i in range(2)),
}
if expected-rows:
    raise SystemExit(f"Model differs from var52o: {sorted(expected-rows)}")
print("Verified var52o capture, CB2 and 24 routes. No hardware lease inferred.")
PY
python3 -B tools/manet-gmu-embed.py "$HOME/manet-build/var52f/fw/gmu_gen70900.bin" "$out/manet_gmu_file.h"
cp tools/manet-a750-stage.h "$out/manet_a750_stage.h"
flags=(-std=c11 -Wall -Wextra -Werror -I"$out" -I"$ref")
src=("$ref"/ArmSmmu4K{,Context,Program,Streams}.c)
cc -O2 "${flags[@]}" tools/manet-smmu-replay.c "${src[@]}" -o "$out/replay"
"$out/replay" < "$log"
flags+=(-DMANET_STAGE_TEST -DMANET_COMPARE_4K -DMANET_CB2_RO -DMANET_SMMU_LIFECYCLE)
if [[ "$variant" == var52v ]]; then flags+=(-DMANET_RESTORE_CHECK); fi
src+=(tools/manet-a750-map-test.c tools/manet-smmu-lifecycle-test.c)
cc -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all "${flags[@]}" "${src[@]}" -o "$out/test"
"$out/test" | tee "$out/report"
clang-21 -O2 "${flags[@]}" "${src[@]}" -o "$out/test-opt"
"$out/test-opt" > "$out/report-opt"
cmp "$out/report" "$out/report-opt"
echo "Optimized Clang and sanitized builds agree"
