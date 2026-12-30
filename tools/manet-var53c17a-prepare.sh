#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c17-prepare.sh" "$1"
cmp "$HOME/manet-build/var53c17-clean/hk/drivers/board/manet-var53c17-stop.h" "$1/manet-var53c17-stop.h"
python3 -B - "$1" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53c17-stop.h'
s=p.read_text()
assert s.count('if(low!=3)return;')==1
# gen7_halt_gbif waits on each bit, not on an edge. Accept a level-only
# client only for the observed 1/3 traffic pattern with both ACKs held.
s=s.replace('        if(bit==1 && !(ack&2))low|=2;', '''        if(bit==1 && !(ack&2))low|=2;
        for(unsigned j=0;j<32;j++){
            f5_wait();
            if(bus[1]!=ack || !c17_guard(a,q,bit,0,0,0))return;
        }
        if(low==2 && ack!=3)return;''')
s=s.replace('    if(low!=3)return;', '''    if(low!=3 && !(low==2 && c17_seen==10 && base==3 && bus[1]==3))return;
    if(!c15_retired || !c15_prepared || a->h[16]!=232 || a->h[17]!=232 ||
       a->h[28]!=28 || a->h[29]!=28 || (a->g[0x26c30/4]&(1u<<30)))return;
    hakios_say("manet-gpu: c17a stable=32 client_level_only=%u arb_activity=1\\\\n",(unsigned)(low==2));'''.replace('\\\\n','\\n'))
p.write_text(s)
PY
