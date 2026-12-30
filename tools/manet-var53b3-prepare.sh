#!/bin/bash
# Stage only into the fresh build directory, never edit the frozen b2 header.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
test ! -e "$dest/manet-var53b-platform.h"
test ! -e "$dest/manet-var53b3.h"
cmp "$root/hk/arch/arm64/kernel/gic_v3_irq.c" "$HOME/manet-build/hk/arch/arm64/kernel/gic_v3_irq.c"
python3 -B "$root/tools/manet-var53b2.py" "$dest/b2-frozen.h"
cmp "$dest/b2-frozen.h" "$HOME/manet-build/var53b2-clean/hk/drivers/board/manet-var53b-platform.h"
cp "$root/tools/manet-var53b3.h" "$dest/"
sed '/^static uint32_t b53_backup/i #include "manet-var53b3.h"
    /ok=!rc && answer && b53_guard(&p) && b53_walk(manet_pool.mem);/a\    if(ok) ok=b3_fault_only(\&p,saved);
' "$dest/b2-frozen.h" > "$dest/manet-var53b-platform.h"
grep -q 'ok=b3_fault_only(&p,saved)' "$dest/manet-var53b-platform.h"
