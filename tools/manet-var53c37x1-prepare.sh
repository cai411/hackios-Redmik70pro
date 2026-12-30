#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c35c-prepare.sh" "$1"
for f in manet-var53b5y.h manet-var53c24-inbox.h manet-var53c22-pair.h manet-var53c23-batches.h manet-var53c1-ring.h manet-var53c20-worker.h; do
    cmp "$HOME/manet-build/var53c35c-clean/hk/drivers/board/$f" "$1/$f"
done

python3 -B "$root/tools/manet-var53c37u-stage.py" "$1"

python3 -B "$root/tools/manet-var53c37v-stage.py" "$1"

python3 -B "$root/tools/manet-var53c37w-stage.py" "$1"

python3 -B "$root/tools/manet-var53c37x-stage.py" "$1"

python3 -B "$root/tools/manet-var53c37x1-stage.py" "$1"
