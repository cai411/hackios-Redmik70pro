#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base=$HOME/manet-build
cd "$base"
if [ ! -d z20a7 ]; then
  mkdir z20a7
  cp -a z20a6/{mesa,abi,unixnu,import.index} z20a7/
fi
cd z20a7
export PATH="$base/z17/deps/usr/bin:/usr/lib/llvm-21/bin:$PATH"
export PYTHONPATH="$base/z17/deps/usr/lib/python3/dist-packages"
export LD_LIBRARY_PATH="$base/z17/deps/usr/lib/x86_64-linux-gnu"
export GIT_INDEX_FILE="$PWD/import.index"
v=mesa/src/freedreno/vulkan
cp "$repo/tools/"{manet-z20a4-solid.h,manet-z20a7-draw.inc} "$v/"
python3 -B - <<'PY'
from pathlib import Path
v=Path('mesa/src/freedreno/vulkan')
def edit(name,changes):
    text=(Path('../z20a6')/v/name).read_text()
    for key,repl in changes:
        if text.count(key)!=1: raise ValueError(key)
        text=text.replace(key,repl)
    (v/name).write_text(text)
edit('manet-z17-kmd.h',[('p.flags == NativeAdrenoParamsHostImport || manet26::supported(p)','p.flags == 0x40000049u')])
anchor='/* The size class of an allocation:'
end='   bo->map = pointer;'
edit('tu_knl_darwin.cc',[(anchor,'#include "manet-z20a7-draw.inc"\n'+anchor),
 (end,end+'\n   if (trace20.sid && trace20.pixels==pointer && size==Z18_PAYLOAD) target27={dev,reply.handle,trace20.sid};'),
 ('(dw.conn && (dw.params.flags & NativeAdrenoParamsSubmitManifest))','(dw.conn && manet26::supported(dw.params))')])
PY
git -C mesa add -f src/freedreno/vulkan/{manet-z17-kmd.h,manet-z20a4-solid.h,manet-z20a7-draw.inc,tu_knl_darwin.cc}
git -C mesa diff --quiet
python3 -Bu "$repo/tools/manet-z17-build.py"
python3 -B - "$repo" <<'PY'
import sys,runpy
from pathlib import Path
repo=Path(sys.argv[1])
sys.path.insert(0,str(repo/'tools'))
driver=runpy.run_path(str(repo/'tools/manet-z17-link.py'))['driver']
out=repo/'out/z20a7-parts'
out.mkdir(exist_ok=True)
driver.__globals__['out']=out
driver()
PY
llvm-nm-21 -gU libmanetTurnip.dylib | grep ' T _manet_draw27$'
