#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c13-prepare.sh" "$1"
for f in manet-var53b5y.h manet-var53c1-ring.h; do
    cmp "$HOME/manet-build/var53c13-clean/hk/drivers/board/$f" "$1/$f"
done
python3 -B - "$1" <<'PY'
from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53b5y.h'
s=p.read_text().replace('c13 surfaces','c14 surfaces').replace('*done==seq-1','*done==seq-2')
p.write_text(s)
if d==Path('hk/drivers/board'):
    p=d.parent/'iokit/BoardGPU.cpp'
    assert p.read_bytes()==(Path.home()/'manet-build/var53c13-clean'/p).read_bytes()
    s=p.read_text()
    for a,b in [('seq>37','seq>69'),('now<=37','now<=69'),('*done!=seq-1','*done!=seq-2')]:
        assert s.count(a)==1
        s=s.replace(a,b)
    p.write_text(s)
p=d/'manet-var53c1-ring.h'
s=p.read_text().replace('f<16;f++','f<32;f++')
s=s.replace('        if(pos+283>8192 || !c53_ready(a) || gx[0x201])return false;', '''        unsigned seq=7+2*f,start=pos;
        if(!c53_ready(a) || gx[0x201] || gx[0x802]!=0x20c || pos>=8192 ||
           gx[0x806]!=pos || gx[0x807]!=pos || c53_result[1]!=seq-2 ||
           c53_result[193]!=(f?seq-3:0))return false;
        if(pos+283>=8192){
            /* The previous batch retired. Pad the tail with one legal NOP.
             * Publish the new low WPTR only after both spans are coherent. */
            unsigned tail=8192-pos;
            if(tail<2 || tail>283 || pos<=283)return false;
            ring[pos]=c53_pkt(0x10,tail-1);
            memset(ring+pos+1,0,4*(tail-1));
            pos=0;
            hakios_say("manet-gpu: c14 wrap=%u tail=%u frame=%u\\n",start,tail,f);
        }''')
i=s.index('        unsigned seq=7+2*f;')
j=s.index('        if(manet_c12_swap',i)
s=s[:i]+'''        ring[pos++]=c53_pkt(0x46,4);ring[pos++]=0x08000031;
        ring[pos++]=0x61048304;ring[pos++]=0;ring[pos++]=seq-1;
        unsigned mid=pos;
'''+s[j:]
s=s.replace('        if(!c13_kick(a,pos,seq))return false;', '''        if(pos+5>=8192 || mid+101!=pos+5 || !c53_ready(a) ||
           gx[0x806]!=start || gx[0x807]!=start || c53_result[1]!=seq-2)return false;
        ring[pos]=c53_pkt(0x46,4);ring[pos+1]=0x08000031;
        ring[pos+2]=0x61048004;ring[pos+3]=0;ring[pos+4]=seq;
#ifndef B53_HOST
        FlushPoC_DcacheRegion((vm_offset_t)ring,32768);
#endif
        b53_fence(NULL);
        if(!c53_ready(a))return false;
        c53_put(gx+0x807,mid);
        c53_put(gx+0x807,pos+5);
        unsigned draw=c53_result[193];
#ifdef B53_HOST
        c1_emulate(gx,c53_result,ring,mid,seq-1);
#endif''')
s=s.replace('seen!=seq-1','seen!=seq-2')
s=s.replace('c13 async=%u slot=%u seen=', 'c14 async=%u slot=%u draw=%u retired=%u seen=').replace('seq,f&1,seen,ready','seq,f&1,draw,c53_result[193],seen,ready')
s=s.replace('if(!ok || !c53_ready(a))return false;', '''if(!ok || !c53_ready(a) || c53_result[193]!=seq-1 ||
           (draw!=seq-1 && draw!=(f?seq-3:0)))return false;''')
s=s.replace('c13 frame=', 'c14 frame=')
s=s.replace('    if(x5_access(a)){\n        c53_put(gx+0x808,3);','''    if(x5_access(a)){
        unsigned stable=0;
        for(unsigned i=0;i<100 && c53_ready(a);i++){
            if(gx[0x806]==gx[0x807] && !(gx[0x210]&0x80000000u) &&
               !gx[GEN7_CP_HW_FAULT] && !gx[GEN7_CP_INTERRUPT_STATUS] &&
               !gx[GEN7_CP_PROTECT_STATUS] && !gx[0x201])stable++;
            else stable=0;
            if(stable==8)break;
            f5_wait();
        }
        if(!x5_access(a))return;
        hakios_say("manet-gpu: c14 idle=%u r=%u w=%u shadow=%u final=%u draw=%u status=%#x\\\\n",
            stable,gx[0x806],gx[0x807],c53_result[0],c53_result[1],c53_result[193],gx[0x210]);
#ifndef B53_HOST
        if(stable!=8 || !c53_ready(a) || (fill && (c53_result[1]!=69 || c53_result[193]!=68)))
            panic("manet-gpu: c14 drain unconfirmed, retain resources");
#endif
        c53_put(gx+0x808,3);''')
assert 'c14 idle=' in s and 'if(!c13_kick(a,pos,seq))' not in s
p.write_text(s)
PY
