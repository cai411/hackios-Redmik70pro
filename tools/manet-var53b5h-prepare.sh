#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5g-prepare.sh" "$dest"
for f in manet-var53b3.h manet-var53b4.h manet-var53b5.h manet-var53b5d.h manet-var53b5f.h manet-var53b5f-run.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5g-clean/hk/drivers/board/$f" "$dest/$f"
done
python3 -B - "$dest/manet-var53b5f-run.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
a='    if(a->fw && f5_active(a,0) && !(g[0x16600/4]&1) && !g[0x16618/4]){'
assert s.count(a)==1
s=s.replace(a,r'''    /* HFI status rose with FW_READY on manet. Still require a fresh
     * command consumption and a matched reply, never infer one from status. */
    if(a->fw && f5_active(a,0) && (g[0x16070/4]&0xfff)==0x100 &&
       g[0x16600/4]<=1 && g[0x16618/4]<=1 && f5_route(a,2) && f5_image(a,0x27)){
        hakios_say("manet-gpu: b5h hfi_start ctrl=%#x status=%#x\n",g[0x16618/4],g[0x16600/4]);''')
p.write_text(s)
PY
