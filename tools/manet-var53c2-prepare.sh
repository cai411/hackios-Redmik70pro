#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53c1-prepare.sh" "$dest"
for f in manet-var53c.h manet-var53c1-ring.h manet-var53b5y.h manet-a750-fill.h; do
    cmp "$HOME/manet-build/var53c1-clean/hk/drivers/board/$f" "$dest/$f"
done
bash "$root/tools/manet-a750-context-fill.sh" "$dest"
python3 -B - "$dest" <<'PY'
from pathlib import Path
import sys
base=Path(sys.argv[1])
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
p=base/'manet-var53b5y.h'
s=p.read_text()
edit('if(i==1536+48)want=', 'if(i==1536+80)want=y5_pa(35)|0xec3;\n        if(i==1536+48)want=')
edit('p[1536+48]=','p[1536+80]=y5_pa(35)|0xec3;\n    p[1536+48]=')
edit('leaves=32','leaves=33')
p.write_text(s)
p=base/'manet-var53c.h'
s=p.read_text()
edit('pages=32','pages=33')
p.write_text(s)
p=base/'manet-var53c1-ring.h'
s=p.read_text()
edit('#include "manet-a750-fill.h"','#include "manet-a750-context-fill.h"')
lo=s.index('        memcpy(ring+24')
hi=s.index('        unsigned pixels=',lo)
s=s[:lo]+r'''        uint32_t *ib=(uint32_t *)(y5_base+35*4096);
        unsigned words=sizeof(c53_fill_words)/4;
        if(words!=164)return;
        ib[0]=c53_pkt(0x3d,3);ib[1]=0x61049004;ib[2]=0;ib[3]=0x75000011;
        memcpy(ib+4,c53_fill_words,sizeof(c53_fill_words));
        ib[168]=c53_pkt(0x3d,3);ib[169]=0x61049008;ib[170]=0;ib[171]=0x75000022;
#ifndef B53_HOST
        FlushPoC_DcacheRegion((vm_offset_t)ib,4096);
#endif
        b53_fence(NULL);
        const uint32_t run[]={
            c53_pkt(0x17,1),0x80000001,
            c53_pkt(0x17,1),0x80000003,c53_pkt(0x1f,1),15,
            c53_pkt(0x17,1),0x80000003,c53_pkt(0x46,1),0x26,
            c53_pkt(0x17,1),0x80000001,
            0x40000001|(0x50eu<<8)|((1u^__builtin_parity(0x50e))<<27),1,
            c53_pkt(0x46,1),0x31,c53_pkt(0x3c,6),3,0x50f,0,1,1,0,
            c53_pkt(0x46,1),0x32,c53_pkt(0x46,1),0x33,c53_pkt(0x26,0),
            c53_pkt(0x17,1),0x88000001,c53_pkt(0x3f,3),0x61050000,0,172,
            c53_pkt(0x17,1),1,c53_pkt(0x46,1),0x18,c53_pkt(0x46,1),0x19,
            c53_pkt(0x26,0)};
        memcpy(ring+24,run,sizeof(run));
        bool finished=c1_submit(a,24+sizeof(run)/4,3);
        b53_fence(NULL);
        hakios_say("manet-gpu: c2 ib=%#x,%#x done=%u\n",scratch[1],scratch[2],(unsigned)finished);
'''+s[hi:]
edit('else extra+=scratch[i]!=(i?0:0xa7500001u);','else extra+=scratch[i]!=(i==0?0xa7500001u:i==1?0x75000011u:i==2?0x75000022u:0);')
edit('        c53_put(gx+0x808,3);','''        c53_put(gx+0x808,3);
        (void)f5_poll(gx+0x808,2,2,100);''')
p.write_text(s)
PY
