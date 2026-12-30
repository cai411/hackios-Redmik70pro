#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53c3-prepare.sh" "$dest"
for f in manet-var53c1-ring.h manet-var53c.h manet-var53b5y.h; do
    cmp "$HOME/manet-build/var53c3-clean/hk/drivers/board/$f" "$dest/$f"
done
python3 -B - "$dest/manet-var53c1-ring.h" "$root/tools/manet-var53c4-pixel.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
lo=s.index('    if(dma){')
hi=s.index('    if(x5_access(a)){',lo)
s=s[:lo]+'    if(dma)fill=c4_pixel(a,ring,scratch);\n'+s[hi:]
at=s.index('static void c53_run')
p.write_text(s[:at]+Path(sys.argv[2]).read_text()+'\n'+s[at:])
PY
