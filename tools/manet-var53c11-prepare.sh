#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c10-prepare.sh" "$1"
for n in manet-var53b5y.h manet-var53c1-ring.h; do
    cmp "$HOME/manet-build/var53c10-clean/hk/drivers/board/$n" "$1/$n"
done
python3 -B - "$1" "$root" <<'PY'
from pathlib import Path
import sys
base,root=map(Path,sys.argv[1:])
p=base/'manet-var53b5y.h'
s=p.read_text()
i=s.index('static bool y5_reserve')
s=s[:i]+'''static vm_offset_t c11_va;
#ifndef B53_HOST
extern uintptr_t manet_c11_create(void);
extern unsigned manet_c11_read(volatile uint32_t *,unsigned,unsigned *);
#else
static unsigned manet_c11_read(volatile uint32_t *done,unsigned seq,unsigned *digest)
{
    if(*done!=seq)return 2;
    unsigned h=2166136261u;
    for(unsigned i=0;i<1664;i++)h=(h^((uint32_t *)c11_va)[i])*16777619u;
    *digest=h;
    return 1;
}
#endif
'''+s[i:]
s=s.replace('    /* Tables 0..3','''#ifdef B53_HOST
    c11_va=y5_base+46*4096;
    for(unsigned i=0;i<2048;i++)((uint32_t *)c11_va)[i]=0xc1100000u+i;
#else
    c11_va=manet_c11_create();
    hakios_say("manet-gpu: c11 surface=%u width=828 stride=3328 bgra=1\\n",(unsigned)!!c11_va);
    if(!c11_va)return false;
#endif
    /* Tables 0..3''')
for a,b in [('page>=46','page>=48'),('addr=y5_base+page*4096','addr=page<46?y5_base+page*4096:c11_va+(page-46)*4096'),('1536+74','1536+76'),('i<46;i++','i<48;i++'),('i<10;i++','i<12;i++'),('leaves=32','leaves=34')]:
    assert s.count(a)==1,a
    s=s.replace(a,b)
p.write_text(s)
p=base/'manet-var53c1-ring.h'
s=p.read_text()
s=s[:s.index('/* Inclusive endpoints')]+(root/'tools/manet-var53c11-bgra.h').read_text()+'\n'+s[s.index('static void c53_run'):]
p.write_text(s.replace('c10_run(a,','c11_run(a,'))
p=base/'manet-var53c.h'
p.write_text(p.read_text().replace('pages=42','pages=44'))
PY
if [[ $1 == hk/drivers/board || $1 == */hk/drivers/board ]]; then
    file=drivers/iokit/MiniIOMobileFramebuffer.cpp
    cmp "hk/$file" "$HOME/manet-build/var53c10-clean/hk/$file"
    cmp "hk/$file" xnu27-cc/iokit/Kernel/MiniIOMobileFramebuffer.cpp
    printf '\n' >> "hk/$file"
    cat "$root/tools/manet-var53c11-surface.inc" >> "hk/$file"
fi
