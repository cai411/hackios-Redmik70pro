#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5z-prepare.sh" "$dest"
for f in manet-var53b5{v,f-run,f,y}.h manet-var53b3.h manet-gx-images.h; do
    cmp "$HOME/manet-build/var53b5z-clean/hk/drivers/board/$f" "$dest/$f"
done
cp "$root/tools/manet-var53c.h" "$dest/"
python3 -B - "$dest" <<'PY'
from pathlib import Path
import sys,hashlib,re
base=Path(sys.argv[1])
ref=Path('/mnt/d/ios/work/ref-ace5-lab/xnu/files/bsd/dev')
def pinned(name,h):
    b=(ref/name).read_bytes()
    assert hashlib.sha256(b).hexdigest()==h
    return b.decode()
regs=pinned('giulia_gpu_regs.h','01f3718b4812bfc52b1f0c27b07e4ccd56daf9b69629a86fd8a92e8d1e14c535')
start=pinned('giulia_gpu_start.h','323139426a3d6ce3df9e5fbca2efc1a8ed5549980b50b3f361d51f6958c39b0f')
pairs=start.split('const uint32_t pairs[][2]={',1)[1].split('};',1)[0]
# No secure video / trusted memory configuration on manet.
pairs=re.sub(r'\{GEN7_RBBM_SECVID_[^}]*\},','',pairs)
assert 'SECVID' not in pairs and pairs.count('{')==44,pairs.count('{')
(base/'manet-c-regs.h').write_text(regs+'\nstatic const uint32_t c53_pairs[][2]={'+pairs+'};\n')
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
p=base/'manet-var53b3.h'
s=p.read_text()
edit('id==B3_GLOBAL ? 1u : 2u','id==B3_GLOBAL ? 1u : id==709 ? 4u : 2u')
edit('    if(fields_ok) fields_ok=b5f_boot(p,&w,&parked);','''#ifndef B53_HOST
    if(fields_ok){
        fields_ok=b3_idle(d,709) && gic_v3_spi_attach(709,false,b3_interrupt,&w)==KERN_SUCCESS;
        if(fields_ok)attached=3;
    }
#endif
    if(fields_ok) fields_ok=b5f_boot(p,&w,&parked);''')
edit('    if(attached==2) gic_v3_spi_detach(B3_CB2);','''    if(attached==3)gic_v3_spi_detach(709);
    if(attached>=2)gic_v3_spi_detach(B3_CB2);''')
p.write_text(s)
p=base/'manet-var53b5f.h'
s=p.read_text()
edit('static bool f5_route(', 'static bool c53_bound;\nstatic bool f5_route(')
edit('(i==5?B3_MATCH:0)','(i==5?B3_MATCH:(!i && c53_bound?0x80000000u:0))')
edit('(i==5?route:0x20000)','(i==5?route:(!i && c53_bound?0:0x20000))')
p.write_text(s)
p=base/'manet-var53b5y.h'
s=p.read_text()
edit('guard 35','result 35')
edit('if(i==1536+48)want=y5_pa(34)|0xe03;', 'if(i==1536+48)want=y5_pa(34)|0xe03;\n        if(i==1536+49)want=y5_pa(35)|0xe03;')
edit('p[1536+48]=y5_pa(34)|0xe03;', 'p[1536+48]=y5_pa(34)|0xe03;\n    p[1536+49]=y5_pa(35)|0xe03;')
edit('leaves=41','leaves=42')
p.write_text(s)
p=base/'manet-var53b5v.h'
s=p.read_text()
edit('static void v5_power(', '#include "manet-var53b5y.h"\n#include "manet-var53c.h"\nstatic void v5_power(')
edit('    bool vote=v5_vote(a);','''    bool publish=c53_publish(a);
    hakios_say("manet-gpu: c53 published=%u ctl=%#x fsr=%#x global=%#x irq=%u\\n",
        (unsigned)publish,(a->cb-0x2000/4)[0],(a->cb-0x2000/4)[0x58/4],a->s[0x48/4],a->w->latched);
    if(!publish)return;
    bool vote=v5_vote(a);''')
edit('    if(!x5_owned(a))return;',r'''    if(on && c53_ready(a)){
        c53_run(a);
        hakios_say("manet-gpu: c53 final fsr=%#x global=%#x irq=%u info=%#x\n",
            (a->cb-0x2000/4)[0x58/4],a->s[0x48/4],a->w->latched,*info);
    }
    if(!x5_owned(a))return;''')
p.write_text(s)
p=base/'manet-var53b5f-run.h'
s=p.read_text()
edit('#include "manet-var53b5y.h"','')
edit('    volatile uint32_t *page=(volatile uint32_t *)ml_io_map(0x3d0c000,0x4000);','''    x5_gx=(volatile uint32_t *)ml_io_map(0x3d00000,0x40000);
    volatile uint32_t *page=x5_gx?x5_gx+0xc000/4:NULL;''')
edit('    x5_gx=(volatile uint32_t *)ml_io_map(0x3d00000,0x4000);','')
edit('    manet_pool.visibility=MANET_EXPOSED;', '''    vm_offset_t result=ml_io_map_unmappable(kvtophys(y5_base+32*4096),16384,VM_WIMG_WCOMB);
    if(!result){ml_io_unmap(alias,16384);return false;}
    c53_result=(volatile uint32_t *)(result+3*4096);
    manet_pool.visibility=MANET_EXPOSED;''')
p.write_text(s)
PY
