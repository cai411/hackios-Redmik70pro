#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5r-prepare.sh" "$dest"
for f in manet-var53b5j.h manet-var53b5i.h manet-var53b5f-run.h manet-var53b5f.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5r-clean/hk/drivers/board/$f" "$dest/$f"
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
edit('static void p5_snapshot(','''/* Passive readback of the existing verified Gen7_2_x RSCC setup.
 * Word indices and expected fixed board addresses are inherited from m. */
struct s5_config_sample {
    uint32_t raw[17];
    unsigned valid,match;
};
static struct s5_config_sample s5_config_read(volatile uint32_t *r,volatile uint32_t *p)
{
    struct s5_config_sample t={0};
    for(unsigned i=0;i<17;i++){
        uint32_t v=i<16?manet_stream_read(r+j5_index[i]):manet_stream_read(p+0x1148);
        uint32_t expected=i<16?j5_data[i]:0;
        t.raw[i]=v;
        if(v!=0xffffffffu){
            t.valid|=1u<<i;
            if(v==expected)t.match|=1u<<i;
        }
    }
    return t;
}
static void p5_snapshot(''')
skip='''        hakios_say("manet-gpu: b5r stage=%u expected_reset=%u observed=0\\n",stage,reset);
        return;'''
assert s.count(skip)==3
s=s.replace(skip,'''        hakios_say("manet-gpu: b5r stage=%u expected_reset=%u observed=0\\n",stage,reset);
        hakios_say("manet-gpu: b5s stage=%u expected_reset=%u observed=0\\n",stage,reset);
        return;''')
edit('''        t.raw[5],t.raw[6],t.raw[7],t.raw[8],t.raw[9]);
}
static bool j5_handshake''','''        t.raw[5],t.raw[6],t.raw[7],t.raw[8],t.raw[9]);
    if(t.valid!=0x3ff || !q->configured || !f5_active(a,reset) || !j5_off(a)){
        hakios_say("manet-gpu: b5s stage=%u expected_reset=%u observed=0\\n",stage,reset);
        return;
    }
    struct s5_config_sample c=s5_config_read(q->r,q->p);
    if(!q->configured || !f5_active(a,reset) || !j5_off(a)){
        hakios_say("manet-gpu: b5s stage=%u expected_reset=%u observed=0\\n",stage,reset);
        return;
    }
    hakios_say("manet-gpu: b5s stage=%u expected_reset=%u observed=1 valid=%#x match=%#x\\n",stage,reset,c.valid,c.match);
    hakios_say("manet-gpu: b5s stage=%u part=0 raw=%#x,%#x,%#x,%#x,%#x,%#x\\n",
        stage,c.raw[0],c.raw[1],c.raw[2],c.raw[3],c.raw[4],c.raw[5]);
    hakios_say("manet-gpu: b5s stage=%u part=1 raw=%#x,%#x,%#x,%#x,%#x,%#x\\n",
        stage,c.raw[6],c.raw[7],c.raw[8],c.raw[9],c.raw[10],c.raw[11]);
    hakios_say("manet-gpu: b5s stage=%u part=2 raw=%#x,%#x,%#x,%#x,%#x\\n",
        stage,c.raw[12],c.raw[13],c.raw[14],c.raw[15],c.raw[16]);
}
static bool j5_handshake''')
p.write_text(s)
PY
