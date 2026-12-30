#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c15a-prepare.sh" "$1"
for f in manet-var53b5f.h manet-var53b5f-run.h manet-var53b5v.h manet-var53c1-ring.h; do
    cmp "$HOME/manet-build/var53c15a-clean/hk/drivers/board/$f" "$1/$f"
done
cp "$root/tools/manet-var53c16-restart.h" "$1/"
python3 -B - "$1" <<'PY'
from pathlib import Path
import sys
d=Path(sys.argv[1])
def edit(name,pairs):
    p=d/name
    s=p.read_text()
    for a,b in pairs:
        assert a in s,a
        s=s.replace(a,b)
    p.write_text(s)
if d==Path('hk/drivers/board'):
    for name,code in [('BoardGPU.cpp','''
extern "C" bool manet_c16_reset_fences(volatile uint32_t *);
extern "C" bool manet_c16_reset_fences(volatile uint32_t *done)
{
    if(!done || done!=c12Done || *done!=69 || c12Next!=71 ||
       c12Expected[0]!=67 || c12Expected[1]!=69)return false;
    c12Expected[0]=c12Expected[1]=0;
    c12Next=7;
    return true;
}
'''),('MiniIOMobileFramebuffer.cpp','''
extern "C" bool manet_c16_reset_fences(volatile uint32_t *);
extern "C" bool manet_c16_front(volatile uint32_t *);
extern "C" bool manet_c16_front(volatile uint32_t *done)
{
    if(c12Front!=1 || c12Pending || !c12Surf[0] || !c12Surf[1] ||
       c12Surf[0]->shownReading || c12Surf[1]->shownReading!=1 ||
       !MiniIOSurfaceDrawn(c12Surf[1],0) || c12_digest(c12Surf[1])!=c12Hash ||
       !manet_c16_reset_fences(done))return false;
    OSDecrementAtomic((volatile SInt32 *)&c12Surf[1]->shownReading);
    c12Front=2;c12Hash=0;
    return !c12Surf[1]->shownReading;
}
''')]:
        p=d.parent/'iokit'/name
        assert p.read_bytes()==(Path.home()/'manet-build/var53c15a-clean'/p).read_bytes()
        with p.open('a') as f:f.write(code)
edit('manet-var53b5f.h',[
 ('static bool f5_stage','static bool c16_warm;\nstatic unsigned c16_log;\nstatic bool f5_stage'),
 ('|| manet_stream_read(ram+k)!=b53_backup[k]', '|| (!c16_warm && manet_stream_read(ram+k)!=b53_backup[k])'),
 ('if(manet_stream_read(ram+k)!=(hit?', 'if((hit || !c16_warm) && manet_stream_read(ram+k)!=(hit?'),
 ('0x4052,0,0x07090100','0x4052,c16_log,0x07090100'),
 ('!(g[0x16600/4]&1)', '(c16_warm?g[0x16600/4]<=1:!(g[0x16600/4]&1))'),
 ('0x10030c','(c16_warm?0x80030cu:0x10030cu)')])
edit('manet-var53b5v.h',[('bool publish=c53_publish(a);','bool publish=c16_warm?(c53_bound && v5_layout(a) && y5_check() && c53_bank(a,0x27)):c53_publish(a);')])
edit('manet-var53c1-ring.h',[
 ('0xff112030+f','(c16_warm?0xff914060u:0xff112030u)+f'),
 ('0x750b0001','(c16_warm?0x75160002u:0x750b0001u)'),
 ('0xa7500001','(c16_warm?0xa7500002u:0xa7500001u)')])
edit('manet-var53b5f-run.h',[
 ('#include "manet-var53c15a-cycle.h"','#include "manet-var53c15a-cycle.h"\n#include "manet-var53c16-restart.h"'),
 ('    c15_retired=false;', '    c16_warm=false;c16_log=0;\n    c15_retired=false;'),
 ('    a->phase=7;','''c16_release:
    hakios_say("manet-gpu: c16 pass=%u release=1\\n",1u+(unsigned)c16_warm);
    a->phase=7;'''),
 ('            a->ack=f5_query(a);','''            a->ack=f5_query(a);
            hakios_say("manet-gpu: c16 query=%u echo=%#x value=%#x\\n",a->ack,a->h[1237],a->value);'''),
 ('if(started && y5_ready(a))','if(started && (c16_warm?y5_check():y5_ready(a)))'),
 ('    /* No resource teardown', '''    if(slept && !c16_warm){
        if(c16_restart(a,&power))goto c16_release;
        hakios_say("manet-gpu: c16 restart stopped\\n");
        return;
    }
    /* No resource teardown''')])
PY
