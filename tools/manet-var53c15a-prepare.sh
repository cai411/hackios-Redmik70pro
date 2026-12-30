#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c15-prepare.sh" "$1"
cmp "$HOME/manet-build/var53c15-clean/hk/drivers/board/manet-var53b5f-run.h" "$1/manet-var53b5f-run.h"
cp "$root/tools/manet-var53c15a-cycle.h" "$1/"
python3 -B - "$1/manet-var53b5f-run.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text().replace('#include "manet-var53b5v.h"','#include "manet-var53b5v.h"\n#include "manet-var53c15a-cycle.h"')
s=s.replace('    bool slept=j5_handshake(a,&power,true);','    bool slept=c15a_cycle(a,&power);')
s=s.replace('c15 sleep=', 'c15a cycle=')
s=s.replace('No wake or teardown in this build.', 'No resource teardown after the RSC cycle.')
assert s.count('c15a_cycle(a,&power)')==1
p.write_text(s)
PY
