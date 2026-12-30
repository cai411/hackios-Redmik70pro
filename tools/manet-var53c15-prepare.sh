#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c14a-prepare.sh" "$1"
for f in manet-var53c1-ring.h manet-var53b5v.h manet-var53b5f-run.h manet-var53b5j.h; do
    cmp "$HOME/manet-build/var53c14a-clean/hk/drivers/board/$f" "$1/$f"
done
cp "$root/tools/manet-var53c15-sleep.h" "$1/"
python3 -B - "$1" <<'PY'
from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53c1-ring.h'
s=p.read_text().replace('static void c53_run','static bool c15_retired;\nstatic void c53_run')
s=s.replace('    c9a_finish(a);','''    c9a_finish(a);
    c15_retired=fill && !c9a_owned && c53_ready(a) && c53_result[1]==69 &&
        c53_result[193]==68 && gx[0x806]==1415 && gx[0x807]==1415 &&
        !(gx[0x210]&0x80000000u) && !gx[0x201] && !gx[GEN7_CP_HW_FAULT] &&
        !gx[GEN7_CP_INTERRUPT_STATUS] && !gx[GEN7_CP_PROTECT_STATUS];''')
assert s.count('c15_retired=')==1
p.write_text(s)
p=d/'manet-var53b5v.h'
s=p.read_text().replace('static void v5_power', '''#include "manet-var53c15-sleep.h"
static bool c15_prepared;
static void v5_power''')
s=s.replace('    f5_wr(g+0x16644/4,1u<<31);','''    if(c15_retired)c15_snapshot(a,0);
    f5_wr(g+0x16644/4,1u<<31);''')
s=s.replace('    bool off=f5_poll(status,1,1,2000);','''    c15_prepared=c15_retired && c15_prepare(a);
    hakios_say("manet-gpu: c15 retired=%u prepared=%u\\n",(unsigned)c15_retired,(unsigned)c15_prepared);
    bool off=f5_poll(status,1,1,2000);''')
assert s.count('c15_prepare(a)')==1
p.write_text(s)
p=d/'manet-var53b5f-run.h'
s=p.read_text().replace('    a->phase=1;', '''    c15_retired=false;c15_prepared=false;
    a->phase=1;''')
s=s.replace('                if(!j5_off(a))return;', '''                if(!j5_off(a) || (c15_retired && !c15_prepared))return;''')
s=s.replace('    /* Reassert reset', '''    if(c15_prepared && (!c15_clean(a) || !j5_off(a) || !power.configured ||
       !m5_fixed(power.r) || power.r[257] || (power.r[4]&(1u<<16)) ||
       g[0x26c1c/4] || (g[0x26c30/4]&(1u<<30))))return;
    /* Reassert reset''')
i=s.index('    /* This build intentionally stops')
j=s.index('    if(!first_boot_done)',i)
s=s[:i]+'''    const bool first_boot_done=q_attempted && q_ok && c15_retired && c15_prepared;
'''+s[j:]
s=s.replace('    if(!slept)return;', '''    hakios_say("manet-gpu: c15 sleep=%u reset=%u off=%u req=%#x rsc=%#x busy=%#x hold=1\\n",
        (unsigned)slept,a->reset,(unsigned)j5_off(a),g[0x26c1c/4],power.r[4],power.r[257]);
    /* No wake or teardown in this build. CB0 remains translated, so the
     * legacy CB2-only removal path must not run. */
    if(c53_bound || !slept)return;''')
assert 'c15 sleep=' in s and 'c15_retired=false' in s
p.write_text(s)
PY
