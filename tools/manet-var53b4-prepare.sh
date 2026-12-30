#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b3-prepare.sh" "$dest"
for f in manet-var53b3.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b3-clean/hk/drivers/board/$f" "$dest/$f"
done
test ! -e "$dest/manet-var53b4.h"
cp "$root/tools/manet-var53b4.h" "$dest/"
sed -i '/^static bool b3_fault_only/i #include "manet-var53b4.h"
    /bool matched=false,restored=false;/a\    bool fields_ok=false;
    /matched=b3_ok(p,\&w,saved,B3_MATCH);/a\    if(matched) fields_ok=b4_fields(p,\&w,saved);
    s/return ok;$/return ok \&\& fields_ok;/
' "$dest/manet-var53b3.h"
grep -q 'if(matched) fields_ok=b4_fields' "$dest/manet-var53b3.h"
grep -q 'return ok && fields_ok;' "$dest/manet-var53b3.h"
