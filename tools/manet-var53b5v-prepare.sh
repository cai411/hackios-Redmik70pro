#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5u-prepare.sh" "$dest"
for f in manet-var53b5u.h manet-var53b5f-run.h manet-var53b5f.h; do
    cmp "$HOME/manet-build/var53b5u-clean/hk/drivers/board/$f" "$dest/$f"
done
cp "$root/tools/manet-var53b5v.h" "$dest/"
sed -i '/^#include "manet-var53b5u.h"/a #include "manet-var53b5v.h"
    /if(!j5_off(a))return;/i\                if(started)v5_power(a);
' "$dest/manet-var53b5f-run.h"
test "$(grep -c 'v5_power(a)' "$dest/manet-var53b5f-run.h")" = 1
