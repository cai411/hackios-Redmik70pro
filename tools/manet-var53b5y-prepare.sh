#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5x-prepare.sh" "$dest"
for f in manet-var53b5v.h manet-var53b5f-run.h manet-var53b5u.h; do
    cmp "$HOME/manet-build/var53b5x-clean/hk/drivers/board/$f" "$dest/$f"
done
cp "$root/tools/manet-var53b5y.h" "$dest/"
python3 -B - "$dest" "$root" <<'PY'
from pathlib import Path
import sys,runpy,struct
base,root=map(Path,sys.argv[1:])
sys.path.insert(0,str(root/'tools'))
mod=runpy.run_path(str(root/'tools/manet-a750-gx-plan.py'))
fw=Path.home()/'manet-build/var52f/fw'
mod['plan'](fw,root/'dist/xnu-var53b5u-start-container-t51.log')
with (base/'manet-gx-images.h').open('x') as out:
    for name,_,size,digest in mod['IMAGES']:
        data=(fw/f'gen70900_{name}.fw').read_bytes()
        if mod['hashlib'].sha256(data).hexdigest()!=digest:raise ValueError(name)
        out.write('static const uint32_t y5_'+name+'[]={\n')
        for i in range(4,size,32):
            out.write(''.join(f'0x{v:08x},' for v, in struct.iter_unpack('<I',data[i:i+32]))+'\n')
        out.write('};\n')
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
p=base/'manet-var53b5f-run.h'
s=p.read_text()
edit('#include "manet-var53b5v.h"','#include "manet-var53b5v.h"\n#include "manet-var53b5y.h"')
edit('if(started)v5_power(a);','if(started && y5_ready(a))v5_power(a);')
edit('if(!x5_gx || !u5_reserve()){','if(!x5_gx || !y5_reserve() || !u5_reserve()){')
p.write_text(s)
p=base/'manet-var53b5v.h'
s=p.read_text()
edit('        bool valid=r!=',r'''        if(x5_access(a)){
            unsigned lo=x5_gx[0x830],hi=x5_gx[0x831];
            if(x5_access(a)){
                unsigned aq=x5_gx[0xb70],ah=x5_gx[0xb71];
                hakios_say("manet-gpu: b5y cp_base=%#x,%#x aqe0=%#x,%#x wrote=0 guard=%u\n",
                    lo,hi,aq,ah,(unsigned)x5_access(a));
            }
        }
        bool valid=r!=''')
p.write_text(s)
PY
