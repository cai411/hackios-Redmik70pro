#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5h-prepare.sh" "$dest"
for f in manet-var53b3.h manet-var53b4.h manet-var53b5.h manet-var53b5d.h manet-var53b5f.h manet-var53b5f-run.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5h-clean/hk/drivers/board/$f" "$dest/$f"
done
python3 -B "$root/tools/manet-var53b5i-dts.py" "$dest/manet-var53b5i-data.h"
test ! -e "$dest/manet-var53b5i.h"
cp "$root/tools/manet-var53b5i.h" "$dest/"
python3 -B - "$dest/manet-var53b5f-run.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s='#include "manet-var53b5i.h"\n'+p.read_text()
a='    /* Reassert reset'
assert s.count(a)==1
s=s.replace(a,r'''    if(a->ack){
        unsigned tables=i5_tables(a);
        hakios_say("manet-gpu: b5i tables=%u cmd=%u/%u msg=%u/%u core=0\n",
            tables,a->h[16],a->h[17],a->h[28],a->h[29]);
    }
    /* Reassert reset''')
a=s.index('    if(!a->reset || bus[0]')
b=s.index('    a->drained=1;',a)
s=s[:a]+r'''    if(!a->reset || bus[0] || !f5_clean(a) || !f5_route(a,2) || !f5_image(a,0x27))return;
    unsigned base=bus[1];
    if(base!=0 && base!=3)return;
    f5_wr(bus,1);
    if(bus[0]!=1)return;
    bool client=f5_poll(bus+1,3,1,500);
    unsigned one=bus[1];
    hakios_say("manet-gpu: b5i baseline=%#x client=%#x\n",base,one);
    if((one!=1 && one!=3) || g[0x16000/4]!=1 || !f5_clean(a) || bus[0]!=1 ||
       !f5_route(a,2) || !f5_image(a,0x27))return;
    f5_wr(bus,2);
    if(bus[0]!=2)return;
    bool arb=f5_poll(bus+1,3,2,500);
    unsigned two=bus[1];
    hakios_say("manet-gpu: b5i arbiter=%#x transition=%u\n",two,(unsigned)(client && one==1 && arb && two==2));
    if(!client || one!=1 || !arb || two!=2 || bus[0]!=2 || !f5_clean(a))return;
    if(base==3){
        /* Client ACK was already high. Require a fresh edge on both bits. */
        if(g[0x16000/4]!=1 || !f5_route(a,2) || !f5_image(a,0x27))return;
        f5_wr(bus,1);
        if(bus[0]!=1 || !f5_poll(bus+1,3,1,500) || bus[1]!=1 ||
           !f5_clean(a) || g[0x16000/4]!=1 || !f5_route(a,2) || !f5_image(a,0x27))return;
        f5_wr(bus,2);
        if(bus[0]!=2 || !f5_poll(bus+1,3,2,500) || bus[1]!=2 || !f5_clean(a))return;
    }
    hakios_say("manet-gpu: b5i fresh=1 final=2\n");
'''+s[b:]
p.write_text(s)
PY
