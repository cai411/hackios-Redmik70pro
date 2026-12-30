#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53c6a-prepare.sh" "$dest"
cmp "$HOME/manet-build/var53c6a-clean/hk/drivers/board/manet-var53c1-ring.h" "$dest/manet-var53c1-ring.h"
python3 -B - "$dest/manet-var53c1-ring.h" "$root/tools/manet-var53c7-clean.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
i=s.index('    c6a_copy(ring+1364')
j=s.index('static bool c6_run',i)
s=s[:i]+Path(sys.argv[2]).read_text()+'\n'+s[j:]
p.write_text(s.replace('altfill=', 'verified='))
PY
