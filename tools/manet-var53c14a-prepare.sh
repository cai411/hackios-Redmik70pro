#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c14-prepare.sh" "$1"
cmp "$HOME/manet-build/var53c14-clean/hk/drivers/board/manet-var53c1-ring.h" "$1/manet-var53c1-ring.h"
python3 -B - "$1/manet-var53c1-ring.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
i=s.index('        c53_put(gx+0x807,mid);')
j=s.index('        unsigned seen=',i)
s=s[:i]+'''        /* Queue independent rectangles back to back. A copy depends on
         * the color resolve: retire the draw before queuing both halves. */
        c53_put(gx+0x807,mid-123);
        c53_put(gx+0x807,mid);
        unsigned draw=c53_result[193],waited=0;
#ifdef B53_HOST
        c1_emulate(gx,c53_result,ring,mid,seq-1);
#endif
        for(;waited<2000 && c53_ready(a);waited++){
            b53_fence(NULL);
            if(c53_result[193]==seq-1 && gx[0x806]==mid)break;
            f5_wait();
        }
        if(waited==2000 || !c53_ready(a) || gx[0x806]!=mid || gx[0x807]!=mid ||
           gx[0x201] || gx[GEN7_CP_HW_FAULT] || gx[GEN7_CP_INTERRUPT_STATUS] ||
           gx[GEN7_CP_PROTECT_STATUS] || c53_result[193]!=seq-1 || c53_result[1]!=seq-2)return false;
        c53_put(gx+0x807,mid+48);
        c53_put(gx+0x807,pos+5);
'''+s[j:]
s=s.replace('        if(!ok || !c53_ready(a) || c53_result[193]', '''        hakios_say("manet-gpu: c14a batch=%u mid=%u wait=%u\\\\n",f,mid,waited);
        if(!ok || !c53_ready(a) || c53_result[193]''')
i=s.index('        if(match!=26496')
j=s.index('        hakios_say("manet-gpu: c14 frame=',i)
s=s[:i]+'''        unsigned swap=0;
        if(match==26496 && copy==26496 && pad==128 && !extra && !gx[0x201])
            swap=manet_c12_swap(c53_result+1,seq,&hash,1);
        if(swap!=1){
            hakios_say("manet-gpu: c14a fail=%u src=%u copy=%u pad=%u extra=%u swap=%u a=%#x b=%#x irq=%#x\\\\n",
                f,match,copy,pad,extra,swap,src[0],dst[0],gx[0x201]);
            return false;
        }
'''+s[j:]
s=s.replace(r'\\n"',r'\n"')
p.write_text(s)
PY
