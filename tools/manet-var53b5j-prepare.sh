#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5i-prepare.sh" "$dest"
for f in manet-var53b3.h manet-var53b4.h manet-var53b5.h manet-var53b5d.h manet-var53b5f.h manet-var53b5f-run.h manet-var53b5i.h manet-var53b5i-data.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5i-clean/hk/drivers/board/$f" "$dest/$f"
done
test ! -e "$dest/manet-var53b5j.h"
cp "$root/tools/manet-var53b5j.h" "$dest/"
python3 -B - "$dest" <<'PY'
from pathlib import Path
import sys
base=Path(sys.argv[1])
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
p=base/'manet-var53b5i.h'
s=p.read_text()
edit('    unsigned tx=seq==2?4:56,rx=seq==2?4:8;', '''    if(!((seq==2 && id==15 && words==52) || (seq==3 && id==3 && words==160) ||
         (seq==4 && id==11 && words==4) || (seq==5 && id==14 && words==2)))return false;
    unsigned tx=seq==2?4:seq==3?56:seq==4?216:220,rx=4*(seq-1);
    unsigned padded=(words+3u)&~3u;''')
s=s.replace('tx+words','tx+padded').replace('i<words;i++','i<padded;i++')
p.write_text(s)
p=base/'manet-var53b5f-run.h'
s=p.read_text()
edit('#include "manet-var53b5i.h"','#include "manet-var53b5i.h"\n#include "manet-var53b5j.h"')
edit('    a->phase=6;',r'''    struct j5_power power={0};
    hakios_say("manet-gpu: b5j prepare=1\n");
    if(!j5_prepare(a,&power))return;
    hakios_say("manet-gpu: b5j power_ready=1\n");
    a->phase=6;''')
edit('tables,a->h[16],a->h[17],a->h[28],a->h[29]);','''tables,a->h[16],a->h[17],a->h[28],a->h[29]);
        if(tables==2)j5_core(a);''')
edit('    unsigned base=bus[1];',r'''    if(!j5_handshake(a,&power,true))return;
    bool restored=j5_restore(a,&power);
    hakios_say("manet-gpu: b5j power_restore=%u gx_off=%u\n",(unsigned)restored,(unsigned)j5_off(a));
    if(!restored || !j5_off(a) || !f5_active(a,1))return;
    unsigned base=bus[1];''')
p.write_text(s)
PY
