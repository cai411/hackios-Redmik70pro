#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5j-prepare.sh" "$dest"
for f in manet-var53b5j.h manet-var53b5i.h manet-var53b5f-run.h manet-var53b5f.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5j-clean/hk/drivers/board/$f" "$dest/$f"
done
python3 -B - "$dest/manet-var53b5j.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
edit('old[16],gate,enable,start;', 'old[16],gate,enable,start,active;')
edit('q->enable && q->enable!=0x80000001','q->enable && q->enable!=0x101 && q->enable!=0x80000001')
edit('    if(q->enable){','''    if(p[0x1140]!=q->enable || p[0x1148]!=q->start || r[4]!=status)return false;
    if(q->enable==0x80000001){''')
edit('    q->configured=p[0x1140]==0x80000001 && !p[0x1148] && !r[257];',r'''    q->active=p[0x1140];
    hakios_say("manet-gpu: b5k enabled=%#x gate=%#x\n",q->active,r[4]);
    q->configured=(q->active==0x80000001 || (q->enable==0x101 && q->active==0x80000101)) &&
        !p[0x1148] && !r[257];''')
edit('p[0x1140]!=0x80000001 || p[0x1148]', 'p[0x1140]!=q->active || p[0x1148]')
edit('    f5_wr(p+0x1140,0);\n    if(p[0x1140])return false;', '''    f5_wr(p+0x1140,q->enable==0x101 ? q->enable : 0);
    if(p[0x1140]!=(q->enable==0x101 ? q->enable : 0))return false;''')
edit('    return p[0x1140]==q->enable',r'''    hakios_say("manet-gpu: b5k restored=%#x gate=%#x\n",p[0x1140],r[4]);
    return p[0x1140]==q->enable''')
p.write_text(s)
PY
