"""Link a separate offscreen layer test using the retained z20a5 import."""
from pathlib import Path
import subprocess
tools=Path(__file__).resolve().parent
base=Path.home()/'manet-build'
work=base/'z20a7-metal'
work.mkdir(exist_ok=True)
out=tools.parent/'out/z20a7-parts'
out.mkdir(exist_ok=True)
src=base/'z18/bridge-inputs/drivers/AdrenoMetal/NativeBridgeMetalFrontend.mm'
gen=work/'src'
gen.mkdir(exist_ok=True)
subprocess.run(['python3','-B',tools/'manet-z20a5-front.py',src],cwd=gen,check=True)
(work/'front.mm').write_bytes((gen/'front.mm').read_bytes())
ca=(gen/'ca.m').read_text()
ca=ca[:ca.index('static void compose(')]+'#include "manet-z20a7-ca.inc"\n'+ca[ca.index('void manet_z20_layers('):]
ca=ca[:ca.index('        } @finally { if(surface)CFRelease(surface); }')]+'''
            if(!target)return;
'''+ca[ca.index('        CALayer *tree='):]
assert ca.count('compose(tree,target,queue,log);')==1
ca=ca.replace('compose(tree,target,queue,log);','draw27(tree,surface,target,log);\n        } @finally { if(surface)CFRelease(surface); }')
(work/'ca.m').write_text(ca)
link=(tools/'manet-z20a5-link.sh').read_text()
for old,new in [
    ('repo=$(cd "$(dirname "$0")/.." && pwd)','repo="$1"'),
    ('cd "$base/z20a5"','cd "$base/z20a7-metal"'),
    ('z20a5-parts','z20a7-parts'),
    ('obj="$out/bridge.arm64e.o"','obj="$repo/out/z20a5-parts/bridge.arm64e.o"'),
    ('python3 -B "$repo/tools/manet-z20a5-front.py" "$src/NativeBridgeMetalFrontend.mm"',''),
    ('cmp ca.m "$base/z20a3/ca.m"',''),
    ('-Werror -c ca.m','-Werror -I "$repo/tools" -c ca.m')]:
    if old not in link:raise ValueError(old)
    link=link.replace(old,new)
subprocess.run(['bash','-s','--',tools.parent],input=link,text=True,check=True,cwd=work)
