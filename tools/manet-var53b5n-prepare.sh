#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5m-prepare.sh" "$dest"
for f in manet-var53b5j.h manet-var53b5i.h manet-var53b5f-run.h manet-var53b5f.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5m-clean/hk/drivers/board/$f" "$dest/$f"
done
python3 -B - "$dest/manet-var53b5j.h" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
edit('static bool j5_handshake(','''/* Diagnostic only: preserve f5_poll's sample limit and stop criteria. */
struct n5_observation { unsigned samples; uint32_t last; };
static bool n5_poll(volatile uint32_t *r,uint32_t mask,uint32_t goal,
    unsigned limit,struct n5_observation *o)
{
    for(unsigned i=0;i<limit;i++){
        uint32_t v=manet_stream_read(r);
        o->samples=i+1;o->last=v;
        if(v==0xffffffffu)return false;
        if((v&mask)==goal)return true;
        f5_wait();
    }
    return false;
}
static void n5_log(bool sleep,bool first,bool busy,bool guard,bool clear_sent,
    struct n5_observation *a,struct n5_observation *b,uint32_t final,bool ok)
{
    hakios_say("manet-gpu: b5n sleep=%u first_ok=%u first_n=%u first_last=%#x busy_checked=%u busy_ok=%u busy_n=%u busy_last=%#x guard=%u clear_sent=%u final_status=%#x ok=%u\\n",
        (unsigned)sleep,(unsigned)first,a->samples,a->last,(unsigned)(b->samples!=0),
        (unsigned)busy,b->samples,b->last,(unsigned)guard,(unsigned)clear_sent,final,(unsigned)ok);
}
static bool j5_handshake(''')
edit('''    bool done=sleep?f5_poll(q->r+4,1u<<16,1u<<16,1000):
        f5_poll(req+1,2,2,1000);
    if(done)done=f5_poll(q->r+257,0xffffffff,0,1000);
    if(!f5_clock(a) || a->g[0x16000/4]!=1)return false;''','''    struct n5_observation first={0,0xffffffffu},busy={0,0xffffffffu};
    bool first_ok=sleep?n5_poll(q->r+4,1u<<16,1u<<16,1000,&first):
        n5_poll(req+1,2,2,1000,&first);
    bool busy_ok=false;
    if(first_ok)busy_ok=n5_poll(q->r+257,0xffffffffu,0,1000,&busy);
    bool done=first_ok && busy_ok;
    if(!f5_clock(a) || a->g[0x16000/4]!=1){
        n5_log(sleep,first_ok,busy_ok,false,false,&first,&busy,0xffffffffu,false);
        return false;
    }''')
edit('''    return done && status!=0xffffffffu && !!(status&(1u<<16))==sleep &&
        !*req && f5_active(a,1) && j5_off(a);''','''    bool ok=done && status!=0xffffffffu && !!(status&(1u<<16))==sleep &&
        !*req && f5_active(a,1) && j5_off(a);
    n5_log(sleep,first_ok,busy_ok,true,true,&first,&busy,status,ok);
    return ok;''')
p.write_text(s)
PY
