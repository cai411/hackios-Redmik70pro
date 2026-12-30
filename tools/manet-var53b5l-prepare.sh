#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5k-prepare.sh" "$dest"
for f in manet-var53b5j.h manet-var53b5i.h manet-var53b5f-run.h manet-var53b5f.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5k-clean/hk/drivers/board/$f" "$dest/$f"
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
edit('static bool j5_prepare(',r'''static unsigned l5_snapshot(struct j5_power *q,unsigned phase)
{
    unsigned diff=0;
    for(unsigned i=0;i<16;i++){
        uint32_t cur=manet_stream_read(q->r+j5_index[i]);
        if(cur!=q->old[i])diff|=1u<<i;
        if(!phase || cur!=q->old[i])
            hakios_say("manet-gpu: b5l phase=%u i=%u off=%#x old=%#x cur=%#x goal=%#x\n",
                phase,i,j5_index[i]*4,q->old[i],cur,j5_data[i]);
    }
    hakios_say("manet-gpu: b5l phase=%u diff=%#x gate=%#x busy=%#x pdc=%#x\n",
        phase,diff,q->r[4],q->r[257],q->p[0x1140]);
    return diff;
}
static bool j5_prepare(''')
edit('    if(p[0x1140]!=q->enable', '''    if(l5_snapshot(q,0) || !f5_active(a,1) || r[257])return false;
    if(p[0x1140]!=q->enable''')
edit('    f5_wr(r+4,1u<<24);','''    f5_wr(r+4,1u<<24);
    if(l5_snapshot(q,1) || !f5_active(a,1) || r[257])return false;''')
edit('            if(got!=q->old[i])return false;',r'''            hakios_say("manet-gpu: b5l stop=%u old=%#x got=%#x target=%#x\n",i,q->old[i],got,j5_data[i]);
            (void)l5_snapshot(q,2);
            if(got!=q->old[i] || r[257] || !f5_active(a,1))return false;''')
edit('            f5_wr(p+0x1140,q->enable);',r'''            if(p[0x1140]!=q->enable && q->enable==0x80000001 && !p[0x1140])
                f5_wr(p+0x1140,q->enable);
            unsigned diff=l5_snapshot(q,3);
            hakios_say("manet-gpu: b5l rollback=%u\n",(unsigned)(!diff && r[4]==status && !r[257] &&
                p[0x1140]==q->enable && p[0x1148]==q->start));''')
p.write_text(s)
PY
