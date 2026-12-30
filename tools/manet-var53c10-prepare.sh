#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c9a-prepare.sh" "$1"
cmp "$HOME/manet-build/var53c9a-clean/hk/drivers/board/manet-var53c1-ring.h" "$1/manet-var53c1-ring.h"
python3 -B - "$1/manet-var53c1-ring.h" "$root" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def part(a,b):return s[s.index('static '+a):s.index('static '+b)]
out=s[:s.index('static unsigned c4_scan')]+part('unsigned c6_direct','bool c9a_compare')
out+=part('void c9a_finish','bool c8_run')+part('bool c9_pas','bool c9_cold')
out+=(Path(sys.argv[2])/'tools/manet-var53c10-rect.h').read_text()+'\n'
out+=s[s.index('static void c53_run'):].replace('c4_pixel(a,ring,scratch)','c10_run(a,ring,scratch)')
p.write_text(out)
PY
