#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c19-prepare.sh" "$1"
for f in manet-var53b5f-run.h manet-var53c19-service.h manet-var53c1-ring.h; do
    cmp "$HOME/manet-build/var53c19-clean/hk/drivers/board/$f" "$1/$f"
done
cp "$root/tools/manet-var53c20-worker.h" "$1/"
printf '\n#include "manet-var53c20-worker.h"\n' >> "$1/manet-var53b5f-run.h"
