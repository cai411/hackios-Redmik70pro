#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c16-prepare.sh" "$1"
for f in manet-var53c.h manet-var53c16-restart.h; do
    cmp "$HOME/manet-build/var53c16-clean/hk/drivers/board/$f" "$1/$f"
done
python3 -B - "$1" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53c.h'
s=p.read_text()
old='    if(!c53_ready(a) || gx[0x830] || gx[0x831] || gx[0xb70] || gx[0xb71] ||'
assert s.count(old)==1
s=s.replace(old,'''    if(!c53_ready(a))return false;
    unsigned lo=gx[0x830],hi=gx[0x831],r=gx[0x806],w=gx[0x807];
    hakios_say("manet-gpu: c16a warm=%u sqe=%#x,%#x r=%u w=%u ctl=%#x fault=%#x intr=%#x\\n",
        (unsigned)c16_warm,lo,hi,r,w,gx[0x808],gx[GEN7_CP_HW_FAULT],gx[GEN7_CP_INTERRUPT_STATUS]);
    if((lo && (!c16_warm || lo!=0x61000000u)) || hi || r || w ||
       !c53_ready(a) || gx[0x830]!=lo || gx[0x831] || gx[0xb70] || gx[0xb71] ||''')
p.write_text(s)
p=p.with_name('manet-var53c16-restart.h')
s=p.read_text().replace('    x5_gx[GEN7_RBBM_CGC_P2S_STATUS]=1;', '''    x5_gx[GEN7_RBBM_CGC_P2S_STATUS]=1;
    x5_gx[0x830]=warm_fault==4?0x61001000u:0x61000000u;
    if(warm_fault==5)x5_gx[0x806]=x5_gx[0x807]=1415;''')
p.write_text(s)
p=p.with_name('manet-var53b5f-cases.h')
if p.exists() and 'run<=77;' in p.read_text():raise RuntimeError('unexpected prior test')
PY
