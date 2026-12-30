#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5v-prepare.sh" "$dest"
for f in manet-var53b5u.h manet-var53b5v.h manet-var53b5f-run.h manet-var53b5f.h; do
    cmp "$HOME/manet-build/var53b5v-clean/hk/drivers/board/$f" "$dest/$f"
done
python3 -B - "$dest/manet-var53b5v.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def add(anchor,body):
    global s
    assert s.count(anchor)==1
    s=s.replace(anchor,body+'\n'+anchor)
add('    if(!vote || !u5_live(a) || (*info>>31))return;',r'''    hakios_say("manet-gpu: b5w post_vote=%#x irq=%#x clock=%u live=%u\n",
        *status,*info,(unsigned)f5_clock(a),(unsigned)f5_live(a));''')
add('    f5_wr(g+0x16650/4,1u<<30);',r'''    unsigned prior=*info;
    if(prior>>31)return;''')
add('    if(!f5_clock(a) || !f5_route(a,2) || !f5_image(a,0x27))return;',r'''    volatile const uint32_t *cc=a->p->cc;
    hakios_say("manet-gpu: b5w request=1 before=%#x prior=%#x ack=%u irq=%#x live=%#x second=%#x\n",
        before,prior,(unsigned)ack,irq,live,*status);
    hakios_say("manet-gpu: b5w clock=%u route=%u image=%u init=%#x hfi=%#x cc=%#x,%#x,%#x,%#x,%#x\n",
        (unsigned)f5_clock(a),(unsigned)f5_route(a,2),(unsigned)f5_image(a,0x27),
        g[0x16070/4],g[0x16600/4],cc[0x905c/4],cc[0x9168/4],cc[0x9108/4],cc[0x931c/4],cc[0x93f0/4]);''')
p.write_text(s)
PY
