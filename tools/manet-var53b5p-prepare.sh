#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5o-prepare.sh" "$dest"
for f in manet-var53b5j.h manet-var53b5i.h manet-var53b5f-run.h manet-var53b5f.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5o-clean/hk/drivers/board/$f" "$dest/$f"
done
python3 -B - "$dest" <<'PY'
from pathlib import Path
import sys
base=Path(sys.argv[1])
def edit(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
p=base/'manet-var53b5j.h'
s=p.read_text()
s=edit(s,'static bool j5_handshake(','''/* Passive observations only: use the mapped GMU resource, with byte
 * offsets from the GPU-global Gen7 word indices minus 0x68000. */
static void p5_snapshot(struct b5f_state *a,struct j5_power *q,unsigned stage,unsigned reset)
{
    if(!q->configured || !f5_active(a,reset) || !j5_off(a)){
        hakios_say("manet-gpu: b5p stage=%u expected_reset=%u observed=0\\n",stage,reset);
        return;
    }
    uint32_t rpmh=manet_stream_read(a->g+0x163b0/4);
    uint32_t gfx=manet_stream_read(a->g+0x16340/4);
    uint32_t cxbusy=manet_stream_read(a->g+0x26c30/4);
    uint32_t cxbusy2=manet_stream_read(a->g+0x26c34/4);
    uint32_t req=manet_stream_read(a->g+0x26c1c/4);
    uint32_t ack=manet_stream_read(a->g+0x26c20/4);
    uint32_t rsc=manet_stream_read(q->r+4);
    uint32_t rscbusy=manet_stream_read(q->r+257);
    uint32_t pdc=manet_stream_read(q->p+0x1140);
    bool valid=rpmh!=0xffffffffu && gfx!=0xffffffffu && cxbusy!=0xffffffffu &&
        cxbusy2!=0xffffffffu && req!=0xffffffffu && ack!=0xffffffffu &&
        rsc!=0xffffffffu && rscbusy!=0xffffffffu && pdc!=0xffffffffu;
    hakios_say("manet-gpu: b5p stage=%u expected_reset=%u observed=1 valid=%u rpmh=%#x gfx=%#x cxbusy=%#x cxbusy2=%#x req=%#x ack=%#x rsc=%#x rscbusy=%#x pdc=%#x cmd=%u/%u msg=%u/%u\\n",
        stage,reset,(unsigned)valid,rpmh,gfx,cxbusy,cxbusy2,req,ack,rsc,rscbusy,pdc,
        a->h[16],a->h[17],a->h[28],a->h[29]);
}
static bool j5_handshake(''')
p.write_text(s)
p=base/'manet-var53b5f-run.h'
s=p.read_text()
s=edit(s,'        if(tables==2)j5_core(a);','''        if(tables==2){
            j5_core(a);
            p5_snapshot(a,&power,0,0);
        }''')
s=edit(s,'    if(!j5_handshake(a,&power,true))return;','''    p5_snapshot(a,&power,1,1);
    bool slept=j5_handshake(a,&power,true);
    p5_snapshot(a,&power,2,1);
    if(!slept)return;''')
p.write_text(s)
PY
