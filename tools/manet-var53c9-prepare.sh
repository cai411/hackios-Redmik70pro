#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53c8-prepare.sh" "$dest"
cmp "$HOME/manet-build/var53c8-clean/hk/drivers/board/manet-var53c1-ring.h" "$dest/manet-var53c1-ring.h"
python3 -B - "$dest/manet-var53c1-ring.h" "$root" <<'PY'
from pathlib import Path
import sys,struct,hashlib,re
p=Path(sys.argv[1])
root=Path(sys.argv[2])
fw=(Path.home()/'manet-build/var52f/fw/gen70900_zap.mbn').read_bytes()
assert hashlib.sha256(fw).hexdigest()=='cea0a3de70e78bedecbeed4f0c7524f53c26134b739e92eab9a276e5d953b07a'
assert fw[:6]==b'\x7fELF\x01\x01' and struct.unpack_from('<HH',fw,42)==(32,3)
head,load,meta=[struct.unpack_from('<8I',fw,52+i*32) for i in range(3)]
assert head[4]==148 and load[0:7]==(1,4096,4096,4096,1072,1072,0x8000007)
assert meta[1]==8192 and meta[6]==0x2000000 and meta[1]+meta[4]==len(fw)
dts=(root/'dump/manet.dts').read_text(errors='replace')
assert re.search(r'gpu_microcode_region@9b09a000\s*{\s*no-map;\s*reg = <0x0 0x9b09a000 0x0 0x2000>;\s*phandle = <0x303>;',dts)
assert re.search(r'zap-shader\s*{\s*memory-region = <0x303>;',dts)
uefi=(root/'uefi-manet/Platforms/Xiaomi/manetPkg/Library/MemoryMapLib/MemoryMapLib.c').read_text()
assert re.search(r'"PIL_Reserved",\s*0x8BC00000, 0x17580000, AddMem, MEM_RES',uefi)
assert 0x8bc00000<=0x9b098000 and 0x9b09c000<=0x8bc00000+0x17580000
print('ZAP offline layout: load',load[4],'metadata',head[4]+meta[4],'auth not requested')
s=p.read_text()
i=s.index('static bool c4_pixel')
s=s[:i]+(root/'tools/manet-var53c9-cold.h').read_text()+'\n'+s[i:]
lo=s.index('    memcpy(ring+662',s.index('static bool c4_pixel'))
hi=s.index('    /* BR only',lo)
s=s[:lo]+'''    if(!c9_cold(a,ring,s))return false;
'''+s[hi:]
s=s.replace('    bool setup=c53_setup(a);','    if(!c9_pas())return;\n    bool setup=c53_setup(a);')
assert s.count('c9_pas()')==1
p.write_text(s)
PY
