#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5t-prepare.sh" "$dest"
for f in manet-var53b5j.h manet-var53b5i.h manet-var53b5f-run.h manet-var53b5f.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5t-rebuild/hk/drivers/board/$f" "$dest/$f"
done
cp "$root/tools/manet-var53b5u.h" "$dest/"
python3 -B - "$dest/manet-var53b5f-run.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
edit('#include "manet-var53b5j.h"','#include "manet-var53b5j.h"\n#include "manet-var53b5u.h"')
edit('    manet_pool.visibility=MANET_EXPOSED;', '''    if(!u5_reserve()){
        hakios_say("manet-gpu: b5u reserve failed\\n");
        ml_io_unmap(alias,16384);return false;
    }
    manet_pool.visibility=MANET_EXPOSED;''')
edit('            q_ok=j5_core(a);','''            q_ok=j5_core(a);
            if(q_ok){
                bool started=u5_start(a);
                hakios_say("manet-gpu: b5u start=%u alloc=%u next=%#x cmd=%u/%u msg=%u/%u gx_off=%u\\n",
                    (unsigned)started,u5_count,u5_next,a->h[16],a->h[17],a->h[28],a->h[29],(unsigned)j5_off(a));
                if(!j5_off(a))return;
            }''')
edit('stops before HFI START and GPU boot','stops before GPU boot')
p.write_text(s)
PY
