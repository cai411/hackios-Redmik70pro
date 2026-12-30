#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c22a-prepare.sh" "$1"
for f in manet-var53c22-pair.h manet-var53c1-ring.h manet-var53c20-worker.h; do
    cmp "$HOME/manet-build/var53c22a-clean/hk/drivers/board/$f" "$1/$f"
done
python3 -B "$root/tools/manet-var53c22b-stage.py" "$1"
