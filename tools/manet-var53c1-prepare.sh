#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53c-prepare.sh" "$dest"
for f in manet-var53c.h manet-c-regs.h manet-var53b5{v,f-run,f,y,j,i,u}.h; do
    cmp "$HOME/manet-build/var53c-clean/hk/drivers/board/$f" "$dest/$f"
done
bash "$root/tools/manet-a750-fill.sh" "$dest"
cp "$root/tools/manet-var53c1-ring.h" "$dest/"
python3 -B - "$dest" <<'PY'
from pathlib import Path
import sys
base=Path(sys.argv[1])
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
p=base/'manet-var53b5j.h'
s=p.read_text()
lo=s.index('    uint32_t ifpc[]={0,9,1,0x1680}')
hi=s.index('    bool safe=q5_live_off',lo)
s=s[:lo]+'''    uint32_t core[]={0,0,0xfafafafa,0xfafafafa};
    bool ifpc_ack=false,feature=false;
    bool ok=q5_live_off(a) && i5_send(a,4,14,2,core);
'''+s[hi:]
p.write_text(s)
p=base/'manet-var53b5i.h'
s=p.read_text()
edit('(seq==6 && id==14','(seq==4 && id==14')
p.write_text(s)
p=base/'manet-var53b5u.h'
s=p.read_text().replace('0x70010a','0x50010a').replace('tx=228,rx=24','tx=220,rx=16').replace('seq=7;seq<=67','seq=5;seq<=65')
p.write_text(s)
p=base/'manet-var53b5v.h'
s=p.read_text()
s=s[:s.index('    static const unsigned expected')] + '''    return u5_live(a) && !u5_count && u5_next==U5_FIRST &&
        a->h[16]==224 && a->h[17]==224 && a->h[28]==20 && a->h[29]==20;
}
''' + s[s.index('static bool v5_vote'):]
s=s.replace('0xc0041e','0x60041e').replace('280','224').replace('284','228').replace('76','20').replace('==80','==24').replace('!=80','!=24').replace('h[28]=80','h[28]=24')
p.write_text(s)
p=base/'manet-var53b5y.h'
s=p.read_text().replace('0x24000u','0x30000u')
s=s[:s.index('    /* Logical pages')] + '''    if(page>=46)return 0;
#ifdef B53_HOST
    return 0x80000000ULL+page*4096;
#else
    vm_offset_t addr=y5_base+page*4096;
    uint64_t pa=kvtophys(addr);
    if(!pa || pa>>36 || (pa&4095) || pa!=kvtophys(addr&~(vm_offset_t)16383)+(addr&16383))return 0;
    return pa;
#endif
}
''' + s[s.index('static bool y5_check'):]
s=s[:s.index('        if(i==512+256)')] + '''        if(i==512+264)want=y5_pa(3)|3;
        if(i>=1536 && i<1536+21)want=y5_pa(i-1536+4)|0xec3;
        if(i==1536+48)want=y5_pa(34)|0xe03;
        if(i>=1536+64 && i<1536+74)want=y5_pa(i-1536-28)|0xe43;
''' + s[s.index('        if(p[i]!=want'):]
s=s.replace('u5_count!=4','u5_count!=0').replace('i<54','i<46')
s=s[:s.index('    p[512+256]')] + '''    p[512+264]=y5_pa(3)|3;
    for(unsigned i=0;i<21;i++)p[1536+i]=y5_pa(4+i)|0xec3;
    p[1536+48]=y5_pa(34)|0xe03;
    for(unsigned i=0;i<10;i++)p[1536+64+i]=y5_pa(36+i)|0xe43;
''' + s[s.index('#ifndef B53_HOST\n    FlushPoC'):]
s=s.replace('leaves=42 shared=10','leaves=32 shared=0').replace('plan=0x61000000,0x61020000','sqe_only=1 ring=0x61040000')
p.write_text(s)
p=base/'manet-var53b5f.h'
s=p.read_text().replace('!i && c53_bound?0x80000000u','i<2 && c53_bound?(0x80000000u|i)').replace('!i && c53_bound?0:','i<2 && c53_bound?0:')
p.write_text(s)
p=base/'manet-var53b5f-run.h'
s=p.read_text().replace('y5_base+32*4096','y5_base+44*4096').replace('result+3*4096','result')
p.write_text(s)
p=base/'manet-var53c.h'
s=p.read_text().replace('sid=0 pages=42','sid=0+1 pages=32')
edit('    c53_bound=true;', '''    if(s[0xc00/4] || s[0x804/4] || s[0xc04/4]!=0x20000 || !f5_live(a) || !j5_off(a))return false;
    f5_wr(s+0x804/4,0x80000001);
    if(s[0x804/4]!=0x80000001 || s[0xc04/4]!=0x20000 || !c53_bank(a,0x27) || !j5_off(a))return false;
    f5_wr(s+0xc04/4,0);
    c53_bound=true;''')
edit('    c53_put(gx+0xb70,0x61020000);c53_put(gx+0xb71,0);','')
edit('gx[0xb70]==0x61020000','!gx[0xb70]')
s=s[:s.index('static bool c53_send')]+'#include "manet-var53c1-ring.h"\n'
p.write_text(s)
PY
