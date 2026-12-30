#!/bin/bash
set -euo pipefail
tools=$(cd "$(dirname "$0")" && pwd)
bash "$tools/manet-var53c37z2-prepare.sh" "$1"
# Create the z3a planner only in this target's new staging directory.
python3 -B "$tools/manet-var53c37z3a.py" "$1"
