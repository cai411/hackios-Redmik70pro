#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5a-prepare.sh" "$dest"
for f in manet-var53b3.h manet-var53b4.h manet-var53b5.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5a-clean/hk/drivers/board/$f" "$dest/$f"
done
sed -i '/^static bool b5_format(/,$d' "$dest/manet-var53b5.h"
cat "$root/tools/manet-var53b5b.h" >> "$dest/manet-var53b5.h"
