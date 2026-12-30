#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5n-prepare.sh" "$dest"
for f in manet-var53b5j.h manet-var53b5i.h manet-var53b5f-run.h manet-var53b5f.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5n-clean/hk/drivers/board/$f" "$dest/$f"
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
edit('static bool j5_handshake(','''/* Sleep only: confirm status first, then release the request before
 * checking sequence BUSY. Do not relax the BUSY or ownership gate. */
static bool o5_sleep_after_status(struct b5f_state *a,struct j5_power *q,
    volatile uint32_t *req,const struct n5_observation *first)
{
    struct n5_observation busy={0,0xffffffffu};
    uint32_t before=0xffffffffu,after=0xffffffffu,prebusy=0xffffffffu,status=0xffffffffu;
    bool clear_sent=false,busy_ok=false,ok=false;
    unsigned phase=0;
    if(!f5_active(a,1) || !j5_off(a))goto report;
    phase=1;
    before=manet_stream_read(req);
    prebusy=manet_stream_read(q->r+257);
    if((before!=0 && before!=1) || prebusy==0xffffffffu)goto report;
    if(!f5_active(a,1) || !j5_off(a))goto report;
    if(before==1){f5_wr(req,0);clear_sent=true;}
    phase=2;
    if(!f5_active(a,1) || !j5_off(a))goto report;
    after=manet_stream_read(req);
    if(after!=0)goto report;
    phase=3;
    busy_ok=n5_poll(q->r+257,0xffffffffu,0,1000,&busy);
    if(!f5_active(a,1) || !j5_off(a))goto report;
    phase=4;
    status=manet_stream_read(q->r+4);
    ok=busy_ok && status!=0xffffffffu && (status&(1u<<16)) &&
        manet_stream_read(req)==0 && f5_active(a,1) && j5_off(a);
    hakios_say("manet-gpu: b5j sleep=1 status=%#x done=%u\\n",status,(unsigned)busy_ok);
report:
    hakios_say("manet-gpu: b5o first_n=%u first_last=%#x phase=%u req_before=%#x busy_before=%#x clear_sent=%u req_after=%#x busy_ok=%u busy_n=%u busy_last=%#x final_status=%#x ok=%u\\n",
        first->samples,first->last,phase,before,prebusy,(unsigned)clear_sent,after,
        (unsigned)busy_ok,busy.samples,busy.last,status,(unsigned)ok);
    return ok;
}
static bool j5_handshake(''')
edit('''    bool busy_ok=false;
    if(first_ok)busy_ok=n5_poll(q->r+257,0xffffffffu,0,1000,&busy);''','''    if(sleep && first_ok)return o5_sleep_after_status(a,q,req,&first);
    bool busy_ok=false;
    if(first_ok)busy_ok=n5_poll(q->r+257,0xffffffffu,0,1000,&busy);''')
p.write_text(s)
PY
