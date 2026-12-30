#!/bin/bash
set -euo pipefail
tools=$(cd "$(dirname "$0")" && pwd)
bash "$tools/manet-var53c37z3a-prepare.sh" "$1"
