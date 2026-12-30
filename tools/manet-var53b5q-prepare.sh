#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$1
bash "$root/tools/manet-var53b5p-prepare.sh" "$dest"
for f in manet-var53b5j.h manet-var53b5i.h manet-var53b5f-run.h manet-var53b5f.h manet-var53b-platform.h; do
    cmp "$HOME/manet-build/var53b5p-clean/hk/drivers/board/$f" "$dest/$f"
done
python3 -B - "$dest" <<'PY'
from pathlib import Path
import sys
base=Path(sys.argv[1])
def edit(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
p=base/'manet-var53b5i.h'
s=p.read_text()
s=edit(s,'(seq==4 && id==11 && words==4) || (seq==5 && id==14 && words==2)', '(seq==4 && id==11 && words==4) || (seq==5 && id==11 && words==4) || (seq==6 && id==14 && words==2)')
s=edit(s,'unsigned tx=seq==2?4:seq==3?56:seq==4?216:220,rx=4*(seq-1);','unsigned tx=seq==2?4:seq==3?56:216+4*(seq-4),rx=4*(seq-1);')
p.write_text(s)
p=base/'manet-var53b5j.h'
s=p.read_text()
s=edit(s,'''static void j5_core(struct b5f_state *a)
{
    uint32_t sched[]={0,1,1,0},core[]={0,0,0xfafafafa,0xfafafafa};
    bool feature=j5_off(a) && i5_send(a,4,11,4,sched);
    bool ok=feature && j5_off(a) && i5_send(a,5,14,2,core);
    hakios_say("manet-gpu: b5j sched=%u core=%u cmd=%u/%u msg=%u/%u gx_off=%u\\n",
        (unsigned)feature,(unsigned)ok,a->h[16],a->h[17],a->h[28],a->h[29],(unsigned)j5_off(a));
}''','''/* Gen7 feature CTRL: IFPC feature ID 9; probe default hysteresis 0x1680.
 * Do not issue START or a direct GPU power vote. Continue only on exact ACK. */
static bool q5_live_off(struct b5f_state *a)
{
    return f5_live(a) && j5_off(a);
}
static bool j5_core(struct b5f_state *a)
{
    uint32_t ifpc[]={0,9,1,0x1680},sched[]={0,1,1,0},core[]={0,0,0xfafafafa,0xfafafafa};
    bool ifpc_ack=q5_live_off(a) && i5_send(a,4,11,4,ifpc);
    bool feature=ifpc_ack && q5_live_off(a) && i5_send(a,5,11,4,sched);
    bool ok=feature && q5_live_off(a) && i5_send(a,6,14,2,core);
    bool safe=q5_live_off(a);
    hakios_say("manet-gpu: b5q ifpc=%u sched=%u core=%u cmd=%u/%u msg=%u/%u live_gx_off=%u\\n",
        (unsigned)ifpc_ack,(unsigned)feature,(unsigned)ok,a->h[16],a->h[17],a->h[28],a->h[29],(unsigned)safe);
    return ok && safe;
}''')
p.write_text(s)
p=base/'manet-var53b5f-run.h'
s=p.read_text()
s=edit(s,'    if(a->ack){\n        unsigned tables=i5_tables(a);','    bool q_attempted=false,q_ok=false;\n    if(a->ack){\n        unsigned tables=i5_tables(a);')
s=edit(s,'            j5_core(a);\n            p5_snapshot(a,&power,0,0);','''            q_attempted=true;
            q_ok=j5_core(a);
            p5_snapshot(a,&power,0,0);''')
s=edit(s,'    p5_snapshot(a,&power,1,1);\n    bool slept=', '''    p5_snapshot(a,&power,1,1);
    if(q_attempted && !q_ok){
        hakios_say("manet-gpu: b5q keep_resources=1 partial_feature_path=1\\n");
        return;
    }
    bool slept=''')
p.write_text(s)
PY
