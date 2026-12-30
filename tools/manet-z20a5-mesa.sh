#!/usr/bin/env bash
# Isolate both the Mesa source and its build profile from z20a2.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base=$HOME/manet-build
cd "$base"
mkdir z20a5
cp -a z20a2/{mesa,abi,unixnu,import.index} z20a5/
cd z20a5
export PATH="$base/z17/deps/usr/bin:/usr/lib/llvm-21/bin:$PATH"
export PYTHONPATH="$base/z17/deps/usr/lib/python3/dist-packages"
export LD_LIBRARY_PATH="$base/z17/deps/usr/lib/x86_64-linux-gnu"
export GIT_INDEX_FILE="$PWD/import.index"
test "$(git -C mesa write-tree)" = 82334461ff808780bddf0250bd28d6d032fe7fcc
git -C mesa diff --quiet
python3 -B - <<'PY'
from pathlib import Path
from hashlib import sha256
v = Path('mesa/src/freedreno/vulkan')
def edit(name, pin, changes):
    p = v/name
    assert sha256(p.read_bytes()).hexdigest() == pin
    src = p.read_text()
    for anchor, addition in changes:
        if src.count(anchor) != 1:
            raise ValueError(anchor)
        src = src.replace(anchor, anchor + addition)
    p.write_text(src)

edit('tu_device.cc', '44b70da78313ce9223c9f4b91a9390d4269e4fc421eaab6fbc8492e0c24e0cd9', [
    ('#include "tu_device.h"', '\nextern "C" void manet_host_request(const void *, uint64_t, bool);'),
    ('if (host_info && host_info->handleType) {', '''
      manet_host_request(host_info->pHostPointer, pAllocateInfo->allocationSize,
                         host_info->handleType == VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT);''')])
edit('tu_knl_darwin.cc', '6bf13e96035b25719590dbcf2d0679c5c781b824ecb14d5c58cae203c6159e30', [
    ('#include "manet-z17-transport.inc"', r'''
using Trace20 = void (*)(const char *, ...);
static thread_local struct { Trace20 log; const void *pixels; unsigned sid; } trace20;
extern "C" __attribute__((visibility("default"))) void manet_trace20(Trace20, const void *, unsigned);
extern "C" void manet_trace20(Trace20 log, const void *pixels, unsigned sid)
{
   trace20 = {log, pixels, sid};
}
extern "C" void manet_host_request(const void *, uint64_t, bool);
extern "C" void manet_host_request(const void *ptr, uint64_t bytes, bool type)
{
   if (trace20.log)
      trace20.log("manet-z20i: request sid=%u bytes=%llu host=%u aligned4=%u aligned16=%u pixels=%u enabled=%u\n",
                  trace20.sid, (unsigned long long)bytes, (unsigned)type,
                  (unsigned)!(((uintptr_t)ptr | bytes) & 4095),
                  (unsigned)!(((uintptr_t)ptr | bytes) & 16383),
                  (unsigned)(ptr && ptr == trace20.pixels),
                  (unsigned)!!(dw.params.flags & NativeAdrenoParamsHostImport));
}
'''),
    ('kern_return_t kr = dw_call(NativeAdrenoMethodBoImport, &import, sizeof(import), &reply, sizeof(reply));', r'''
   if (trace20.log)
      trace20.log("manet-z20i: import sid=%u handle=%llu rc=%x\n", trace20.sid,
                  (unsigned long long)reply.handle, (unsigned)kr);'''),
    ('   kr = dw_call(NativeAdrenoMethodBoMap, &map, sizeof(map), &mapped, sizeof(mapped));', r'''
   if (trace20.log)
      trace20.log("manet-z20i: map sid=%u handle=%llu rc=%x matched=%u\n", trace20.sid,
                  (unsigned long long)reply.handle, (unsigned)kr, (unsigned)(mapped.iova == iova));
   if (kr == KERN_SUCCESS && mapped.iova != iova)
      kr = kIOReturnBadArgument;''')])
PY
git -C mesa add -f src/freedreno/vulkan/{tu_device.cc,tu_knl_darwin.cc}
python3 -Bu "$repo/tools/manet-z17-build.py"
python3 -B - "$repo" <<'PY'
import sys,runpy
from pathlib import Path
repo=Path(sys.argv[1])
sys.path.insert(0,str(repo/'tools'))
driver=runpy.run_path(str(repo/'tools/manet-z17-link.py'))['driver']
out=repo/'out/z20a5-parts'
out.mkdir(exist_ok=True)
driver.__globals__['out']=out
driver()
PY
llvm-nm-21 -gU libmanetTurnip.dylib | grep ' T _manet_trace20$'
