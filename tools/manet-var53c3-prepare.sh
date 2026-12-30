#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53c1-prepare.sh" "$dest"
for f in manet-var53c.h manet-var53c1-ring.h manet-var53b5y.h; do
    cmp "$HOME/manet-build/var53c1-clean/hk/drivers/board/$f" "$dest/$f"
done
bash "$root/tools/manet-a750-context-fill.sh" "$dest"
cmp "$HOME/manet-build/var53c2-clean/hk/drivers/board/manet-a750-context-fill.h" "$dest/manet-a750-context-fill.h"
python3 -B - "$dest/manet-var53c1-ring.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text().replace('manet-a750-fill.h','manet-a750-context-fill.h')
lo=s.index('        memcpy(ring+24')
hi=s.index('        b53_fence(NULL);',lo)
s=s[:lo]+r'''        /* Keep the original single-thread state after ME_INIT. Omit the
         * leading sync-with-BV packet from the SnapMetal user IB preamble. */
        _Static_assert(sizeof(c53_fill_words)==164*4,"context span");
        memcpy(ring+24,c53_fill_words+2,113*4);
        bool ctx=c1_submit(a,137,3);
        hakios_say("manet-gpu: c3 context=%u\n",(unsigned)ctx);
        bool finished=false;
        if(ctx){
            memcpy(ring+142,c53_fill_words+115,49*4);
            finished=c1_submit(a,191,4);
        }
'''+s[hi:]
s=s.replace('        c53_put(gx+0x808,3);','''        c53_put(gx+0x808,3);
        (void)f5_poll(gx+0x808,2,2,100);''')
p.write_text(s)
PY
