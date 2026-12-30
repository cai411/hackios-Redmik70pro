#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5b-prepare.sh" "$dest"
for f in manet-var53b3.h manet-var53b4.h manet-var53b5.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5b-clean/hk/drivers/board/$f" "$dest/$f"
done
sed -i '/^static bool b5_format(/,$d' "$dest/manet-var53b5.h"
cat "$root/tools/manet-var53b5c.h" >> "$dest/manet-var53b5.h"
sed -i '
    /bool fields_ok=false;/a\    struct b5_view parked={0};
    s/b5_format(p,\&w,saved)/b5_format(p,\&w,saved,\&parked)/
    s/idle \&\& b3_ok(p,\&w,saved,0);/idle \&\& fields_ok \&\& b5_parked(p,\&w,parked.v);/
' "$dest/manet-var53b3.h"
grep -q 'b5_parked(p,&w,parked.v)' "$dest/manet-var53b3.h"
