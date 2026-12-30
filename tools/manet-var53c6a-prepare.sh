#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53c6-prepare.sh" "$dest"
cmp "$HOME/manet-build/var53c6-clean/hk/drivers/board/manet-var53c1-ring.h" "$dest/manet-var53c1-ring.h"
python3 -B - "$dest/manet-var53c1-ring.h" "$root/tools/manet-var53c6a-copy.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
i=s.index('static bool c6_run')
s=s[:i]+Path(sys.argv[2]).read_text()+'\n'+s[i:]
for a,b in [('0x3d6+2*i','0x35c+2*i'),('gx+0x8e10','gx+0x8e18'),('0,23,28,39,40','4,6,10,11,14'),('busy=%u alive=%u valid=%u in=%u out=%u','blocks=%u hit=%u read=%u write=%u drop=%u'),('if(k==2)pass=scan==2;', 'if(k==2)pass=c6a_run(a,ring,s);'),('ibfill=','altfill='),('monitor RB busy, 2D alive, valid pixels, input and output transactions','monitor CCU blocks, hits, 2D reads, writes and dropped color resolves')]:
    assert s.count(a)==1,a
    s=s.replace(a,b)
p.write_text(s)
PY
