#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b4-prepare.sh" "$dest"
for f in manet-var53b3.h manet-var53b4.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b4-clean/hk/drivers/board/$f" "$dest/$f"
done
test ! -e "$dest/manet-var53b5.h"
cp "$root/tools/manet-var53b5.h" "$dest/"
sed -i '/^#include "manet-var53b4.h"/a #include "manet-var53b5.h"
    /if(matched) fields_ok=b4_fields/a\    if(fields_ok) fields_ok=b5_format(p,\&w,saved);
' "$dest/manet-var53b3.h"
grep -q 'fields_ok=b5_format' "$dest/manet-var53b3.h"
