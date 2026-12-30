#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53c7-prepare.sh" "$dest"
cmp "$HOME/manet-build/var53c7-clean/hk/drivers/board/manet-var53c1-ring.h" "$dest/manet-var53c1-ring.h"
python3 -B - "$dest/manet-var53c1-ring.h" "$root/tools/manet-var53c8-bus.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
i=s.index('static bool c6a_run')
s=s[:i]+Path(sys.argv[2]).read_text()+'\n'+s[i:]
assert s.count('return verified!=0;')==1
p.write_text(s.replace('return verified!=0;','return c8_run(a,ring,s);'))
PY
