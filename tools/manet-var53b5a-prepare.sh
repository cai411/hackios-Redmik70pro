#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5-prepare.sh" "$dest"
for f in manet-var53b3.h manet-var53b4.h manet-var53b5.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5-clean/hk/drivers/board/$f" "$dest/$f"
done
python3 -B - "$dest/manet-var53b-platform.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
a='    p->faults|=p->global[0x48/4]|p->cb[0x58/4];'
assert s.count(a)==1
s=s.replace('    uint32_t faults;', '    uint32_t faults,last_cb,last_global,last_mode;')
s=s.replace(a,r'''    uint32_t gf=manet_stream_read(p->global+0x48/4);
    uint32_t cf=manet_stream_read(p->cb+0x58/4);
    uint32_t mode=manet_stream_read(p->global+0x1808/4);
    /* CB_FSR[10:9] is FORMAT. Admit only bit 10 with VA64, never
     * discard any GFSR bit, and never acknowledge either register. */
    p->faults|=gf|(mode==1 ? cf&~0x400u : cf);
    if(cf!=p->last_cb || gf!=p->last_global || mode!=p->last_mode){
        hakios_say("manet-gpu: b5a global=%#x cb=%#x mode=%#x sticky=%#x\n",
            gf,cf,mode,p->faults);
        p->last_cb=cf; p->last_global=gf; p->last_mode=mode;
    }''')
p.write_text(s)
PY
