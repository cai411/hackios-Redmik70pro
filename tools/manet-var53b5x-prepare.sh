#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5w-prepare.sh" "$dest"
for f in manet-var53b5v.h manet-var53b5f-run.h manet-var53b5f.h; do
    cmp "$HOME/manet-build/var53b5w-clean/hk/drivers/board/$f" "$dest/$f"
done
python3 -B - "$dest" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53b5v.h'
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
edit('No GX MMIO or dispatch.', 'Read-only GX status, no dispatch.')
edit('static void v5_power',r'''/* GX_GDSCR bit 0 is a collapse condition, not a fixed CX clock gate.
 * Restrict the alternate check to the interval of our own OOB request. */
static volatile uint32_t *x5_gx;
static bool x5_owned(struct b5f_state *a)
{
    volatile const uint32_t *cc=a->p->cc;
    return (cc[0x9168/4]>>31) && cc[0x9168/4]!=0xffffffffu &&
        !(cc[0x9108/4]&3) && cc[0x931c/4]==0x303 && cc[0x93f0/4]==0x505 &&
        f5_route(a,2) && f5_image(a,0x27) && !a->bus[0] &&
        !a->g[0x16000/4] && (a->g[0x16070/4]&0xfff)==0x100 &&
        a->g[0x16600/4]==1 && a->g[0x16618/4]==1;
}
static bool x5_access(struct b5f_state *a)
{
    return x5_gx && x5_owned(a) && !a->s[0x48/4] && !(a->cb[0x58/4]&~0x400u) &&
        !__atomic_load_n(&a->w->latched,__ATOMIC_ACQUIRE) &&
        (a->p->cc[0x905c/4]&0x80000001u)==0x80000000u &&
        !(a->g[0x16340/4]&3) && (a->g[0x16648/4]>>31) && a->g[0x16648/4]!=0xffffffffu;
}
static void v5_power''')
edit('!(live&3) && f5_live(a) &&','!(live&3) && x5_access(a) &&')
edit('    if(!f5_clock(a) || !f5_route(a,2) || !f5_image(a,0x27))return;',r'''    if(on && x5_access(a)){
        unsigned r=manet_stream_read(x5_gx+0x210);
        unsigned t=x5_access(a)?manet_stream_read(x5_gx+0x213):0xffffffffu;
        bool valid=r!=0xffffffffu && t!=0xffffffffu && x5_access(a);
        hakios_say("manet-gpu: b5x status=%#x status3=%#x valid=%u\n",r,t,(unsigned)valid);
    }
    if(!x5_owned(a))return;''')
edit('    bool off=f5_poll(status,1,1,2000);',r'''    bool off=f5_poll(status,1,1,2000);
    hakios_say("manet-gpu: b5x release_sent=1 irq=%#x gdsc=%#x guard=%u\n",
        *info,cc[0x905c/4],(unsigned)f5_clock(a));''')
p.write_text(s)
p=p.with_name('manet-var53b5f-run.h')
s=p.read_text()
edit('    if(!u5_reserve()){','''    x5_gx=(volatile uint32_t *)ml_io_map(0x3d00000,0x4000);
    if(!x5_gx || !u5_reserve()){''')
p.write_text(s)
PY
