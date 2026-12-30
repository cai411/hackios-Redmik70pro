#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
variant=${1:-var53b}
[[ "$variant" == var53b || "$variant" == var53b6 || "$variant" == var53b6[abc] ]] || exit 2
out=$(mktemp -d "$HOME/manet-build/$variant-host.XXXXXXXX")
echo "$out"
git -C ref/ArmSmmu4K-52m archive caa70b01196ddc4c19f464076478aece48e1e389 | tar -xf - -C "$out"
python3 -B tools/manet-gmu-embed.py "$HOME/manet-build/var52f/fw/gmu_gen70900.bin" "$out/manet_gmu_file.h"
cp tools/manet-a750-stage.h "$out/manet_a750_stage.h"
sed '/^restore:$/i\    if (active_ok && !b53_test_window()) return false;' \
    tools/manet-a750-clock.h > "$out/manet-a750-clock.h"
grep -q 'b53_test_window()' "$out/manet-a750-clock.h"
sed -e 's/reg - cc/reg == \&gcc_vote ? -1 : reg - cc/' \
    -e 's/0x18000 \/ 4/0x38000 \/ 4/' \
    tools/manet-a750-clock-test.c > "$out/clock.c"
sed -e 's/ArmSmmu4KResult \*);/ArmSmmu4KResult *,const uint32_t *);/' \
    -e 's/manet_lifecycle_test(&cfg,&result);/manet_lifecycle_test(\&cfg,\&result,(const uint32_t *)mem[16]);/' \
    tools/manet-a750-map-test.c > "$out/map.c"
flags=(-std=c11 -Wall -Wextra -Werror -I"$out" -Itools -DMANET_STAGE_TEST -DMANET_COMPARE_4K -DMANET_CB2_RO -DMANET_SMMU_LIFECYCLE -DMANET_RESTORE_CHECK)
session_test=tools/manet-var53b-test.c
if [[ "$variant" == var53b6 || "$variant" == var53b6[abc] ]]; then
    cmp tools/manet-a750-session.h "$HOME/manet-build/var53b-clean/hk/drivers/board/manet-a750-session.h"
    python3 -B tools/manet-var53b6-session.py "$out"
    session_test="$out/session-test.c"
    sed -e '1i #define B6_HOST 1' tools/manet-var53b-test.c > "$session_test"
    if [[ "$variant" == var53b6[abc] ]]; then
        python3 -B tools/manet-var53b6a-session.py "$out"
        if [[ "$variant" == var53b6[bc] ]]; then
            python3 -B tools/manet-var53b6b-session.py "$out"
            if [[ "$variant" == var53b6c ]]; then python3 -B tools/manet-var53b6c-session.py "$out"; fi
        fi
    fi
fi
src=("$out"/ArmSmmu4K{,Context,Program,Streams}.c "$out/map.c" "$session_test")
gcc -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all "${flags[@]}" "${src[@]}" -o "$out/test"
"$out/test" | tee "$out/report"
clang-21 -O2 "${flags[@]}" "${src[@]}" -o "$out/opt"
"$out/opt" > "$out/opt.log"
cmp "$out/report" "$out/opt.log"
echo 'GCC sanitized and Clang optimized results agree'
