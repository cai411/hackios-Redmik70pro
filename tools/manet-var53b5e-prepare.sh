#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5d-prepare.sh" "$dest"
for f in manet-var53b3.h manet-var53b4.h manet-var53b5.h manet-var53b5d.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5d-clean/hk/drivers/board/$f" "$dest/$f"
done
test ! -e "$dest/manet-var53b5e.h"
cp "$root/tools/manet-var53b5e.h" "$dest/"
sed -i '/^#include "manet-var53b5d.h"/a #include "manet-var53b5e.h"
    /if(fields_ok) fields_ok=b5d_tcm/a\    if(fields_ok) fields_ok=b5e_trial(p,\&w,\&parked);
    s/No tables were published/No valid descriptors were published/
' "$dest/manet-var53b3.h"
grep -q 'fields_ok=b5e_trial' "$dest/manet-var53b3.h"
