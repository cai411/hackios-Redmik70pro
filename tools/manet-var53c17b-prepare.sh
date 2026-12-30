#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c17a-prepare.sh" "$1"
cmp "$HOME/manet-build/var53c17a-clean/hk/drivers/board/manet-var53c17-stop.h" "$1/manet-var53c17-stop.h"
python3 -B - "$1" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53c17-stop.h'
s=p.read_text()
old=' || (a->g[0x26c30/4]&(1u<<30))'
assert s.count(old)==1
s=s.replace(old,'').replace('!q->configured || q->r[257]>1 || q->r[4]==0xffffffffu || !(q->r[4]&65536)',
'''!q->configured || q->r[257]!=1 || q->r[4]!=0x1010006 ||
       a->g[0x26c30/4]!=0x71000000 || a->g[0x26c34/4]!=0x112''')
s=s.replace('    if(!c15a_guard(a,q)',r'''    hakios_say("manet-gpu: c17b sleep=%#x busy=%#x cx=%#x,%#x\n",
        q->r[4],q->r[257],a->g[0x26c30/4],a->g[0x26c34/4]);
    if(!c15a_guard(a,q)''')
p.write_text(s)
PY
