#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5q-prepare.sh" "$dest"
for f in manet-var53b5j.h manet-var53b5i.h manet-var53b5f-run.h manet-var53b5f.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5q-clean/hk/drivers/board/$f" "$dest/$f"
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
edit('static void p5_snapshot(','''/* Gen7 9.1 belongs to Gen7_2_x family. These are RSCC word offsets.
 * Vendor gen7_complete_rpmh_votes checks status bit 0 == 1.
 * A sampled 0xffffffff is invalid, never a completed vote. */
static const unsigned r5_tcs_index[]={0x34a,0x3f2,0x49a,0x542,0x5ea,0x692,0x73a,0x7e2,0x88a,0x932};
struct r5_tcs_sample {
    uint32_t raw[10];
    unsigned valid,complete;
};
static struct r5_tcs_sample r5_tcs_read(volatile uint32_t *r)
{
    struct r5_tcs_sample t={0};
    for(unsigned i=0;i<10;i++){
        uint32_t v=manet_stream_read(r+r5_tcs_index[i]);
        t.raw[i]=v;
        if(v!=0xffffffffu){
            t.valid|=1u<<i;
            if(v&1u)t.complete|=1u<<i;
        }
    }
    return t;
}
static void p5_snapshot(''')
edit('''        hakios_say("manet-gpu: b5p stage=%u expected_reset=%u observed=0\\n",stage,reset);
        return;''','''        hakios_say("manet-gpu: b5p stage=%u expected_reset=%u observed=0\\n",stage,reset);
        hakios_say("manet-gpu: b5r stage=%u expected_reset=%u observed=0\\n",stage,reset);
        return;''')
edit('''        a->h[16],a->h[17],a->h[28],a->h[29]);
}
static bool j5_handshake''','''        a->h[16],a->h[17],a->h[28],a->h[29]);
    /* Keep every control action, gate and return from q unchanged. */
    if(!valid || !f5_active(a,reset) || !j5_off(a)){
        hakios_say("manet-gpu: b5r stage=%u expected_reset=%u observed=0\\n",stage,reset);
        return;
    }
    struct r5_tcs_sample t=r5_tcs_read(q->r);
    if(!f5_active(a,reset) || !j5_off(a)){
        hakios_say("manet-gpu: b5r stage=%u expected_reset=%u observed=0\\n",stage,reset);
        return;
    }
    hakios_say("manet-gpu: b5r stage=%u expected_reset=%u observed=1 valid=%#x complete=%#x tcs=%#x,%#x,%#x,%#x,%#x,%#x,%#x,%#x,%#x,%#x\\n",
        stage,reset,t.valid,t.complete,t.raw[0],t.raw[1],t.raw[2],t.raw[3],t.raw[4],
        t.raw[5],t.raw[6],t.raw[7],t.raw[8],t.raw[9]);
}
static bool j5_handshake''')
p.write_text(s)
PY
