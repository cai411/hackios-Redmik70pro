#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5d-prepare.sh" "$dest"
for f in manet-var53b3.h manet-var53b4.h manet-var53b5.h manet-var53b5d.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5d-clean/hk/drivers/board/$f" "$dest/$f"
done
for f in manet-var53b5f.h manet-var53b5f-run.h; do
    test ! -e "$dest/$f"
    cp "$root/tools/$f" "$dest/"
done
sed -i '/^#include "manet-var53b5d.h"/a #include "manet-var53b5f.h"\n#include "manet-var53b5f-run.h"\n#ifdef B53_HOST\n#include "manet-var53b5f-cases.h"\n#endif
    /if(fields_ok) fields_ok=b5d_tcm/a\    if(fields_ok) fields_ok=b5f_boot(p,\&w,\&parked);
' "$dest/manet-var53b3.h"
grep -q 'fields_ok=b5f_boot' "$dest/manet-var53b3.h"
