#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5c-prepare.sh" "$dest"
for f in manet-var53b3.h manet-var53b4.h manet-var53b5.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5c-clean/hk/drivers/board/$f" "$dest/$f"
done
test ! -e "$dest/manet-var53b5d.h"
cp "$root/tools/manet-var53b5d.h" "$dest/"
sed -i '/^#include "manet-var53b5.h"/a #include "manet-var53b5d.h"
    /if(fields_ok) fields_ok=b5_format/a\    if(fields_ok) fields_ok=b5d_tcm(p,\&w,\&parked);
' "$dest/manet-var53b3.h"
python3 -B - "$dest/manet-var53b-platform.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def change(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
change('#include "manet-var53b3.h"\nstatic uint32_t b53_backup[8192];',
       'static uint32_t b53_backup[8192];\n#include "manet-var53b3.h"')
change('if(ok) ok=b3_fault_only(&p,saved);','if(ok && b5d_start(saved)) ok=b3_fault_only(&p,saved); else ok=false;')
a=s.index('    if(ok && !h[212]')
b=s.index('    ml_io_unmap(alias',a)
s=s[:a]+r'''    const uint32_t request[]={0x10030c,125,0,0xfafafafa};
    for(unsigned i=0;i<4;i++) if(h[212+i] || h[1236+i]) ok=false;
    if(ok){
        for(unsigned i=0;i<4;i++) h[212+i]=request[i];
        b53_fence(NULL);
        for(unsigned i=0;i<4;i++) if(h[212+i]!=request[i] || h[1236+i]) ok=false;
        if(h[16] || h[17] || h[28] || h[29]) ok=false;
        for(unsigned i=0;i<4;i++) h[212+i]=0;
        b53_fence(NULL);
        for(unsigned i=0;i<4;i++) if(h[212+i]) ok=false;
    }
    hakios_say("manet-gpu: b5d packet=%u query=125 posted=0 doorbell=0\n",(unsigned)ok);
'''+s[b:]
p.write_text('/* b5d reset-held firmware staging and disabled CB2. */\n'+s[s.index('#ifndef B53_HOST'):])
PY
grep -q 'fields_ok=b5d_tcm' "$dest/manet-var53b3.h"
