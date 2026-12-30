"""Build the matching client, keeping z20a5 and its object file intact."""
from pathlib import Path
import subprocess

tools=Path(__file__).resolve().parent
base=Path.home()/'manet-build'
work=base/'z20a6r1-metal'
work.mkdir(exist_ok=True)
out=tools.parent/'out/z20a6r1-parts'
out.mkdir(exist_ok=True)
src=base/'z18/bridge-inputs/drivers/AdrenoMetal/NativeBridgeMetalFrontend.mm'
gen=work/'src'
gen.mkdir(exist_ok=True)
subprocess.run(['python3','-B',tools/'manet-z20a5-front.py',src],cwd=gen,check=True)
front=(gen/'front.mm').read_text()
anchor='extern "C" void z20_trace(Z20Log log) { z20log.store(log); }'
assert front.count(anchor)==1
front=front.replace(anchor,r'''
#include <dlfcn.h>
extern "C" void z20_trace(Z20Log log) {
 auto previous=z20log.exchange(log);
 if(log || !previous)return;
 void *driver=dlopen("/hakios/hakios/libmanetTurnip.dylib",RTLD_NOW|RTLD_NOLOAD);
 auto stats=driver?(void (*)(uint32_t *))dlsym(driver,"manet_submit26_stats"):nullptr;
 uint32_t d[9]={};
 if(stats)stats(d);
 previous("manet-z26: hook=%u submits=%u ib=%u accesses=%u manifest=%u complete=%u reasons=%x flags=%x waits=%u signals=%u\n",
          (unsigned)!!stats,d[0],d[1],d[2],d[3],d[4],d[5],d[6],d[7],d[8]);
 if(driver)dlclose(driver);
}
''')
(work/'front.mm').write_text(front)
(work/'ca.m').write_bytes((gen/'ca.m').read_bytes())
link=(tools/'manet-z20a5-link.sh').read_text()
for old,new in [
    ('repo=$(cd "$(dirname "$0")/.." && pwd)','repo="$1"'),
    ('cd "$base/z20a5"','cd "$base/z20a6r1-metal"'),
    ('z20a5-parts','z20a6r1-parts'),
    ('obj="$out/bridge.arm64e.o"','obj="$repo/out/z20a5-parts/bridge.arm64e.o"'),
    ('python3 -B "$repo/tools/manet-z20a5-front.py" "$src/NativeBridgeMetalFrontend.mm"','')]:
    if old not in link:
        raise ValueError(old)
    link=link.replace(old,new)
subprocess.run(['bash','-s','--',tools.parent],input=link,text=True,check=True,cwd=work)
