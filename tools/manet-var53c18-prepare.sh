#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c17b-prepare.sh" "$1"
for f in manet-var53b5f.h manet-var53b5f-run.h manet-var53c16-restart.h manet-var53c17-stop.h manet-var53c1-ring.h; do
    cmp "$HOME/manet-build/var53c17b-clean/hk/drivers/board/$f" "$1/$f"
done
cp "$root/tools/manet-var53c18-rebind.h" "$1/"
python3 -B - "$1" <<'PY'
from pathlib import Path
import sys
d=Path(sys.argv[1])
def edit(name,*pairs):
    p=d/name
    s=p.read_text()
    for old,new in pairs:
        assert old in s,old
        s=s.replace(old,new)
    p.write_text(s)
edit('manet-var53b5f.h',('static bool c16_warm;', 'static unsigned c16_warm;'),
     ('c16_warm?0x80030cu', 'c16_warm==2?0x90030cu:c16_warm?0x80030cu'))
edit('manet-var53c16-restart.h',('if(c16_warm ||','if(c16_warm>=2 ||'),('c16_warm=true;', 'c16_warm++;'))
edit('manet-var53c1-ring.h',('c16_warm?0xa7500002u','c16_warm==2?0xa7500003u:c16_warm?0xa7500002u'),
     ('c16_warm?0x75160002u','c16_warm==2?0x75180003u:c16_warm?0x75160002u'),
     ('c16_warm?0xff914060u','c16_warm==2?0xff3870a0u:c16_warm?0xff914060u'))
edit('manet-var53b5f-run.h',('static void f5_execute','''#include "manet-var53c18-rebind.h"
static void f5_execute'''),
     ('if(slept && c16_warm)c17_stop(a,&power);',r'''if(slept && c16_warm)c17_stop(a,&power);
    if(c16_warm==1 && a->removed){
        if(c18_rebind(a,&power) && c16_restart(a,&power))goto c16_release;
        hakios_say("manet-gpu: c18 stopped cleared=%u\n",c17_cleared);
    }'''))
PY
