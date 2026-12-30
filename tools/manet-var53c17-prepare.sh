#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c16a-prepare.sh" "$1"
for f in manet-var53b5f.h manet-var53b5f-run.h manet-var53c.h manet-var53c1-ring.h; do
    cmp "$HOME/manet-build/var53c16a-clean/hk/drivers/board/$f" "$1/$f"
done
cp "$root/tools/manet-var53c17-stop.h" "$1/"
python3 -B - "$1" <<'PY'
from pathlib import Path
import sys
d=Path(sys.argv[1])
def edit(file,*pairs):
    p=d/file
    s=p.read_text()
    for key,value in pairs:
        assert s.count(key)==1,key
        s=s.replace(key,value)
    p.write_text(s)
edit('manet-var53b5f.h',('static bool c53_bound;', 'static unsigned c17_cleared,c17_seen,c17_samples;\nstatic bool c53_bound;'),
 ('==a->root &&','==(c17_cleared>=2?0:a->root) &&'),
 ('==(2ULL<<48) &&','==(c17_cleared>=3?0:(2ULL<<48)) &&'))
edit('manet-var53c.h',('==y5_pa(0) &&','==(c17_cleared?0:y5_pa(0)) &&'))
probe='''
    if(c16_warm){
        for(unsigned k=0;k<64;k++){
            unsigned v=a->bus[1];
            c17_seen|=v<=3?(1u<<v):16u;
            c17_samples++;
        }
    }'''
edit('manet-var53c1-ring.h',*((line,line+probe.replace('\n','\n    ')) for line in
    ('c53_put(gx+0x807,mid);','c53_put(gx+0x807,pos+5);')))
p=d/'manet-var53b5f-run.h'
s=p.read_text()
a=s.index('    /* No resource teardown')
b=s.index('\n}',a)
edit(p.name,(s[a:b],'''    (void)j5_restore; if(slept && c16_warm)c17_stop(a,&power);'''),
    ('static void f5_execute','#include "manet-var53c17-stop.h"\nstatic void f5_execute'),
    ('    c16_warm=false;', '    c17_cleared=c17_seen=c17_samples=0;\n    c16_warm=false;'))
PY
