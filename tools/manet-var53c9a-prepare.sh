#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53c9-prepare.sh" "$dest"
cmp "$HOME/manet-build/var53c9-clean/hk/drivers/board/manet-var53c1-ring.h" "$dest/manet-var53c1-ring.h"
python3 -B - "$dest/manet-var53c1-ring.h" "$root" <<'PY'
from pathlib import Path
import sys,hashlib
p=Path(sys.argv[1])
fw=(Path.home()/'manet-build/var52f/fw/gen70900_zap.mbn').read_bytes()
assert hashlib.sha256(fw).hexdigest()=='cea0a3de70e78bedecbeed4f0c7524f53c26134b739e92eab9a276e5d953b07a'
with p.with_name('manet-c9a-image.h').open('x') as out:
    for name,data in [('meta',fw[:148]+fw[8192:]),('image',fw[4096:4096+1072])]:
        out.write('static const uint8_t c9a_'+name+'[]={'+','.join(map(str,data))+'};\n')
s=p.read_text()
i=s.index('static bool c8_run')
s=s[:i]+(Path(sys.argv[2])/'tools/manet-var53c9a-zap.h').read_text()+'\n'+s[i:]
s=s.replace('return rc!=2 && rc!=SCM_GAVE_UP;', 'return !managed && !rc && available==31 && answer==1;')
s=s.replace('    complete=true;\nrestore:', '''    complete=true;
    if(!passed && !en && count==4 && s[256]==0x5a000000 && s[767]==0x5a0001ff){
        bool unchanged=true;
        for(unsigned i=0;i<512;i++)if(s[256+i]!=0x5a000000+i)unchanged=false;
        if(unchanged && c9a_compare(a,ring,s))passed=128;
    }
restore:''')
assert s.count('c9a_compare(a,ring,s)')==1
assert s.rstrip().endswith('    }\n}')
s=s.rstrip()[:-1]+'    c9a_finish(a);\n}\n'
p.write_text(s)
PY
