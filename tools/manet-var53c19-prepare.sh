#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c18-prepare.sh" "$1"
for f in manet-var53b5f.h manet-var53b5f-run.h manet-var53c16-restart.h manet-var53c18-rebind.h manet-var53c1-ring.h manet-var53b3.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53c18-clean/hk/drivers/board/$f" "$1/$f"
done
cp "$root/tools/manet-var53c19-service.h" "$1/"
python3 -B - "$1" <<'PY'
from pathlib import Path
import sys
d=Path(sys.argv[1])
def edit(name,*pairs):
    p=d/name
    s=p.read_text()
    for old,new in pairs:
        assert old in s,old
        s=s.replace(old,new)
    p.write_text(s)
edit('manet-var53b5f.h',('static unsigned c16_warm;', 'static unsigned c16_warm;\nstatic uint32_t c19_color;'),
 ('c16_warm==2?0x90030cu:c16_warm?0x80030cu:0x10030cu','c16_warm?((c16_warm+7u)<<20)|0x30cu:0x10030cu'))
edit('manet-var53c16-restart.h',('c16_warm>=2','c16_warm>=4088'))
edit('manet-var53c18-rebind.h',('c16_warm!=1','!c16_warm'))
edit('manet-var53c1-ring.h',
 ('(c16_warm==2?0xff3870a0u:c16_warm?0xff914060u:0xff112030u)+f','c19_color+f'),
 ('c16_warm==2?0xa7500003u:c16_warm?0xa7500002u:0xa7500001u','0xa7500001u+c16_warm'),
 ('c16_warm==2?0x75180003u:c16_warm?0x75160002u:0x750b0001u','0x75190001u+c16_warm'))
# Single sleep. Wake is owned by the next submission, never by an idle poll.
edit('manet-var53c15a-cycle.h',('step<=3','step<=1'))
p=d/'manet-var53b5f-run.h'
s=p.read_text()
i=s.index('static void f5_execute')
j=s.index('c16_release:')
k=s.index('    if(slept && !c16_warm)')
l=s.index('static void f5_finish')
setup=s[i:j].replace('f5_execute','c19_setup')
one=s[s.index('\n',j):k].replace('return;','return false;')
s=s[:i]+'''static bool c19_render(struct b5f_state *a,struct j5_power power)
{
    volatile uint32_t *bus=a->bus,*g=a->g;
    unsigned before=bus[1];
    if(before!=0 && before!=3)return false;
'''+one+'''    (void)j5_restore;
    if(slept && c16_warm)c17_stop(a,&power);
    return slept;
}
#include "manet-var53c19-service.h"
'''+setup+'''    c19_install(a,&power);
}
#ifdef B53_HOST
static void f5_execute(struct b5f_state *a,struct b5_view *v)
{
    memset(&c19,0,sizeof(c19));
    c19_setup(a,v);
    if(!c19.online)return;
    c19.busy=1;
    assert(!c19_submit(1,0xff112030) && !c19.done && !f_released);
    c19.busy=0;
    assert(!c19_submit(2,0xff112030) && !c19_submit(1,0xffffffff) && !f_released);
    bool ok=c19_client();
    assert(ok==(!direct_case && !sl_case && !warm_fault && !remap_fault && (!stop_fault || stop_fault==9)));
    if(!ok)assert(c19.failed && !c19_submit(c19.done+1,0xff112030));
    *a=c19.device;
}
#endif
'''+s[l:]
s=s.replace('    f5_execute(&a,parked);','    c19_setup(&a,parked);').replace('    f5_finish(&a);','    if(c19.online)return true;\n    f5_finish(&a);')
p.write_text(s)
if d==Path('hk/drivers/board'):
    edit('manet-var53b3.h',('    struct b3_watch w={0};','    static struct b3_watch w;'),
         ('if(fields_ok) fields_ok=b5f_boot(p,&w,&parked);','''if(fields_ok) fields_ok=b5f_boot(p,&w,&parked);
    if(c19.online){ml_io_unmap(mapping,0x4000);return true;}'''))
    edit('manet-var53b-platform.h',('done:\n    hakios_say("manet-gpu: b2 end','done:\n    if(c19.online)return true;\n    hakios_say("manet-gpu: b2 end'))
PY
