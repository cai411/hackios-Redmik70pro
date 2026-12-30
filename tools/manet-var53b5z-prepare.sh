#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5y-prepare.sh" "$dest"
for f in manet-var53b5y.h manet-var53b5f-run.h manet-var53b5v.h manet-gx-images.h; do
    cmp "$HOME/manet-build/var53b5y-clean/hk/drivers/board/$f" "$dest/$f"
done
python3 -B - "$dest/manet-var53b5y.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
old='    bool good=!ctl && !(fsr&~0x400u) && y5_build() && v5_layout(a);'
assert s.count(old)==1
p.write_text(s.replace(old,r'''    /* Only SCTLR.M gates translation. No CB0 ownership is inferred. */
    bool built=y5_build();
    bool stable=ctl==c[0] && fsr==c[0x58/4] && v5_layout(a);
    bool good=stable && !(ctl&1) && !(fsr&~0x400u) && built;
    hakios_say("manet-gpu: b5z built=%u stable=%u enabled=%u\n",
        (unsigned)built,(unsigned)stable,ctl&1);'''))
PY
