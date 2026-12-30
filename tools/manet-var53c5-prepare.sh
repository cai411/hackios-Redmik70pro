#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53c4-prepare.sh" "$dest"
for f in manet-var53c1-ring.h manet-var53c.h manet-var53b5y.h; do
    cmp "$HOME/manet-build/var53c4-clean/hk/drivers/board/$f" "$dest/$f"
done
python3 -B - "$dest/manet-var53c1-ring.h" "$root/tools/manet-var53c5-state.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
i=s.index('static bool c4_pixel')
s=s[:i]+Path(sys.argv[2]).read_text()+'\n'+s[i:]
old='return c4_scan(s,3,0xff27b427)==2;'
assert s.count(old)==1
p.write_text(s.replace(old,'return c4_scan(s,3,0xff27b427) && c5_run(a,ring,s);'))
PY
