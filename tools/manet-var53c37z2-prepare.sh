#!/bin/bash
set -euo pipefail
tools=$(cd "$(dirname "$0")" && pwd)
bash "$tools/manet-var53c37x2-prepare.sh" "$1"
cp "$tools"/manet-var53c37z2-{row,shadow}.h "$1/"
