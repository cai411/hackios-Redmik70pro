#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c22d-prepare.sh" "$1"
for f in manet-var53c22-pair.h manet-var53c1-ring.h manet-var53c20-worker.h; do
    cmp "$HOME/manet-build/var53c22d-clean/hk/drivers/board/$f" "$1/$f"
done
cp "$root/tools/manet-var53c23-batches.h" "$1/"
sed -i '/^static bool c22_copy(/,$d' "$1/manet-var53c22-pair.h"
printf '\n#include "manet-var53c23-batches.h"\n' >> "$1/manet-var53c22-pair.h"
