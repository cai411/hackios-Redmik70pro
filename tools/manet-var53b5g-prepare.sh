#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5f-prepare.sh" "$dest"
for f in manet-var53b3.h manet-var53b4.h manet-var53b5.h manet-var53b5d.h manet-var53b5f.h manet-var53b5f-run.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5f-clean/hk/drivers/board/$f" "$dest/$f"
done
python3 -B - "$dest/manet-var53b5f-run.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
edit('    if(bus[0] || !f5_poll(bus+1,3,0,500) || !f5_active(a,1) ||', '''    /* HALT is the command. Observe ACK separately. Never use the pre-boot
     * high level as evidence of post-reset drain. */
    uint32_t before=bus[1];
    if(bus[0] || (before!=0 && before!=3) || !f5_active(a,1) ||''')
edit(r'''    hakios_say("manet-gpu: b5f unhalt=1 ack=0 releasing=1\n");
    if(!f5_active(a,1) || bus[0] || (bus[1]&3))return;''',r'''    hakios_say("manet-gpu: b5g unhalt=1 ack=%#x releasing=1\n",before);
    if(!f5_active(a,1) || bus[0] || (bus[1]!=0 && bus[1]!=3) ||
       !f5_route(a,2) || !f5_image(a,0x27))return;''')
edit('    /* Reassert reset',r'''    hakios_say("manet-gpu: b5g live halt=%#x ack=%#x fw=%#x hfi=%#x cmd=%u/%u msg=%u/%u\n",
        bus[0],bus[1],g[0x16070/4],g[0x16600/4],a->h[16],a->h[17],a->h[28],a->h[29]);
    /* Reassert reset''')
edit('    if(!a->reset || bus[0] || (bus[1]&3) || !f5_clock(a))return;',
     '    if(!a->reset || bus[0] || !f5_clock(a) || !f5_poll(bus+1,3,0,500))return;')
p.write_text(s)
PY
