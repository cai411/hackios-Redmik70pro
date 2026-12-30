#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5s-prepare.sh" "$dest"
for f in manet-var53b5j.h manet-var53b5i.h manet-var53b5f-run.h manet-var53b5f.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5s-clean/hk/drivers/board/$f" "$dest/$f"
done
python3 -B - "$dest/manet-var53b5f-run.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
a='''    p5_snapshot(a,&power,1,1);
    if(q_attempted && !q_ok){
        hakios_say("manet-gpu: b5q keep_resources=1 partial_feature_path=1\\n");
        return;
    }
    bool slept=j5_handshake(a,&power,true);'''
b='''    p5_snapshot(a,&power,1,1);
    if(q_attempted && !q_ok)
        hakios_say("manet-gpu: b5q keep_resources=1 partial_feature_path=1\\n");
    /* This build intentionally stops before HFI START and GPU boot.
     * Native gen7_rscc_sleep_sequence requires FIRST_BOOT_DONE. A CORE
     * reply is not that state; never derive the flag from partial ACKs. */
    const bool first_boot_done=false;
    if(!first_boot_done){
        bool safe=power.configured && f5_active(a,1) && j5_off(a);
        hakios_say("manet-gpu: b5t partial=1 first_boot_done=0 skipped_rsc_sleep=1 reason=first_boot_incomplete attempted=%u core_ok=%u guard=%u reset=1 hold=1\\n",
            (unsigned)q_attempted,(unsigned)q_ok,(unsigned)safe);
        return;
    }
    bool slept=j5_handshake(a,&power,true);'''
assert s.count(a)==1
p.write_text(s.replace(a,b))
PY
