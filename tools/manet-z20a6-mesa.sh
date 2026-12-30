#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base=$HOME/manet-build
cd "$base"
if [ ! -d z20a6 ]; then
  mkdir z20a6
  cp -a z20a5/{mesa,abi,unixnu,import.index} z20a6/
fi
cd z20a6
export PATH="$base/z17/deps/usr/bin:/usr/lib/llvm-21/bin:$PATH"
export PYTHONPATH="$base/z17/deps/usr/lib/python3/dist-packages"
export LD_LIBRARY_PATH="$base/z17/deps/usr/lib/x86_64-linux-gnu"
export GIT_INDEX_FILE="$PWD/import.index"
v=mesa/src/freedreno/vulkan
cp "$repo/tools/manet-z20a6-submit.h" "$v/"
python3 -B - <<'PY'
from pathlib import Path
from hashlib import sha256
v=Path('mesa/src/freedreno/vulkan')
def patch(name,pin,edits):
    src=Path('../z20a5')/v/name
    assert sha256(src.read_bytes()).hexdigest()==pin
    text=src.read_text()
    for old,new in edits:
        if text.count(old)!=1: raise ValueError(old)
        text=text.replace(old,new)
    (v/name).write_text(text)
patch('manet-z17-kmd.h','525c680e5ced22006e791146bd0d620d1734a75d82d2c307c6c1ec8c4afb23fd',[
 ('#include "manet-z18-layout.h"','#include "manet-z20a6-submit.h"'),
 ('p.flags == NativeAdrenoParamsHostImport','(p.flags == NativeAdrenoParamsHostImport || manet26::supported(p))')])
patch('tu_knl_darwin.cc','4717eca8d208afa3552fcb00743d4de93772c63b123c7c00435c8ad393352166',[
 ('using Trace20 = void (*)(const char *, ...);',r'''using Trace20 = void (*)(const char *, ...);
// ImportScope20 ends before the submit thread runs. Keep only counters,
// never the IOSurface address or a cross-thread callback.
static pthread_mutex_t submit26_lock=PTHREAD_MUTEX_INITIALIZER;
static uint32_t submit26_data[9];
extern "C" __attribute__((visibility("default"))) void manet_submit26_stats(uint32_t *);
extern "C" void manet_submit26_stats(uint32_t *out) {
   if (!out) return;
   pthread_mutex_lock(&submit26_lock);
   memcpy(out,submit26_data,sizeof(submit26_data));
   pthread_mutex_unlock(&submit26_lock);
}'''),
 ('accesses[NativeAdrenoAbiMaxManifestAccesses];','accesses[NativeAdrenoAbiMaxManifestFlexAccesses];'),
 ('submit->access_count >= NativeAdrenoAbiMaxManifestAccesses','submit->access_count >= NativeAdrenoAbiMaxManifestFlexAccesses'),
 ('      if (!submit->source18 || !submit->dest18 || submit->source18==submit->dest18 ||',r'''      if (!submit->source18 && !submit->dest18) {
         const unsigned n=util_dynarray_num_elements(&submit->commands,NativeAdrenoAbiSubmitBuffer);
         pthread_mutex_lock(&submit26_lock);
         const uint32_t info[]={submit26_data[0]+1,n,submit->access_count,(unsigned)submit->has_manifest,
                     (unsigned)submit->manifest_complete,submit->manifest_reasons,
                     (unsigned)dw.params.flags,wait_count,signal_count};
         memcpy(submit26_data,info,sizeof(info));
         pthread_mutex_unlock(&submit26_lock);
         if (!dw.conn || !manet26::supported(dw.params) || wait_count ||
             !submit->has_manifest || !submit->manifest_complete || submit->manifest_reasons)
            return VK_ERROR_FEATURE_NOT_PRESENT;
         manet26::Packet packet;
         const auto *ib=util_dynarray_element(&submit->commands,NativeAdrenoAbiSubmitBuffer,0);
         const size_t bytes=manet26::encode(packet,DW_TUNNEL_MAGIC,queue->msm_queue_id,
                                 submit->manifest_seq,ib,n,submit->accesses,submit->access_count);
         if (!bytes) return VK_ERROR_FEATURE_NOT_PRESENT;
         auto send=[](const void *in,size_t len,void *out,size_t expected) {
            size_t got=expected;
            return IOConnectCallStructMethod(dw.conn,0,in,len,out,expected ? &got : nullptr)==KERN_SUCCESS &&
                   got==expected;
         };
         if (!manet26::complete(packet,bytes,send))
            return vk_device_set_lost(&dev->vk,"manifest submit or wait failed");
      } else {
      if (!submit->source18 || !submit->dest18 || submit->source18==submit->dest18 ||'''),
 ('          completed!=7)\n         return VK_ERROR_DEVICE_LOST;', '          completed!=7)\n         return VK_ERROR_DEVICE_LOST;\n      }')])
PY
git -C mesa add -f src/freedreno/vulkan/{manet-z17-kmd.h,manet-z20a6-submit.h,tu_knl_darwin.cc}
git -C mesa diff --quiet
python3 -Bu "$repo/tools/manet-z17-build.py"
python3 -B - "$repo" <<'PY'
import sys,runpy
from pathlib import Path
repo=Path(sys.argv[1])
sys.path.insert(0,str(repo/'tools'))
driver=runpy.run_path(str(repo/'tools/manet-z17-link.py'))['driver']
out=repo/'out/z20a6r1-parts'
out.mkdir(exist_ok=True)
driver.__globals__['out']=out
driver()
PY
