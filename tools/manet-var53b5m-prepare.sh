#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5l-prepare.sh" "$dest"
for f in manet-var53b5j.h manet-var53b5i.h manet-var53b5f-run.h manet-var53b5f.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5l-clean/hk/drivers/board/$f" "$dest/$f"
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
edit('j5_data[]={1,0,0,0,0,0x80000021,0,0,','j5_data[]={1,0,0x82204514,0,0x82204510,0x80000021,0x82204520,0,')
edit('static bool j5_off(','''static bool m5_addr(unsigned i){return i==2 || i==4 || i==6;}
static bool m5_fixed(volatile uint32_t *r)
{
    for(unsigned i=2;i<=6;i+=2)
        if(manet_stream_read(r+j5_index[i])!=j5_data[i] ||
           manet_stream_read(r+(i==2?10:i==4?9:8))!=(j5_data[i]&0xffffu))return false;
    return true;
}
static bool j5_off(''')
edit('    if(l5_snapshot(q,0) || !f5_active(a,1) || r[257])return false;',r'''    if(l5_snapshot(q,0) || !f5_active(a,1) || r[257] || !m5_fixed(r))return false;
    hakios_say("manet-gpu: b5m fixed=3 writes=0\n");''')
edit('        f5_wr(r+j5_index[i],j5_data[i]);','''        if(!m5_fixed(r))return false;
        if(m5_addr(i) || q->old[i]==j5_data[i])continue;
        f5_wr(r+j5_index[i],j5_data[i]);''')
edit('                f5_wr(r+j5_index[k],q->old[k]);','''                if(m5_addr(k) || q->old[k]==j5_data[k])continue;
                f5_wr(r+j5_index[k],q->old[k]);''')
edit('        f5_wr(r+j5_index[i],q->old[i]);','''        if(!m5_fixed(r))return false;
        if(m5_addr(i) || q->old[i]==j5_data[i])continue;
        f5_wr(r+j5_index[i],q->old[i]);''')
edit('    f5_wr(p+0x1148,0);','''    if(!m5_fixed(r) || !f5_active(a,1) || r[257])return false;
    f5_wr(p+0x1148,0);''')
edit('    return p[0x1140]==q->enable','    return m5_fixed(r) && p[0x1140]==q->enable')
p.write_text(s)
PY
