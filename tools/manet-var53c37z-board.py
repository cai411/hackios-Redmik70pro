"""One-shot native mask replay after the last fenced stream job."""
from pathlib import Path
import sys
board=Path(sys.argv[1])
base=Path.home()/'manet-build/var53c37x2-clean/hk/drivers/board'
inp=board/'input.c'
gpu=board/'manet-var53c23-batches.h'
for p in (inp,gpu):
    if p.read_bytes()!=(base/p.name).read_bytes(): raise ValueError(p)
def insert(s,key,block):
    if s.count(key)!=1: raise ValueError(key)
    return s.replace(key,block+key)
s=insert(inp.read_text(),'typedef unsigned touch_stats37[12];',r"""
#include <sys/systm.h>
#include "manet-var53c37z-y2.h"
uint8_t manet_y2_a8[MANET_Y2_SRC_N];
uint32_t manet_y2_ref[MANET_Y2_OUT_N];
volatile unsigned manet_y2_state;
unsigned manet_y2_meta[8];

static int manet_stage_y2(const struct manet_y2_desc *d)
{
    if (!manet_input_trace || d->magic != MANET_Y2_MAGIC ||
        d->w != MANET_Y2_W || d->h != MANET_Y2_H ||
        d->ow != MANET_Y2_OW || d->oh != MANET_Y2_OH ||
        d->flags || d->resv || !d->src || !d->ref) return EINVAL;
    int pid=proc_selfpid();
    lck_mtx_lock(&touch_lock);
    bool allow=pid>0 && pid==touch_reader;
    lck_mtx_unlock(&touch_lock);
    if (!allow) return EPERM;
    unsigned idle=0;
    if (!__atomic_compare_exchange_n(&manet_y2_state,&idle,5,false,
                                     __ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)) return EBUSY;
    int err=copyin(d->src,manet_y2_a8,sizeof(manet_y2_a8));
    if (!err) err=copyin(d->ref,manet_y2_ref,sizeof(manet_y2_ref));
    manet_y2_meta[4]=d->cpu_ns;
    __atomic_store_n(&manet_y2_state,err ? 4u : 1u,__ATOMIC_RELEASE);
    return err;
}
""")
s=insert(s,'    static unsigned reports,probes;',"""    if (cmd==_IOW('H',39,struct manet_y2_desc))
        return manet_stage_y2((const struct manet_y2_desc *)data);
""")
g=insert(gpu.read_text(),'static bool c29_run(','''
#include "manet-var53c37z-y2.h"
#include "manet-var53c37z-shadow.h"
''')
g=insert(g,'    /* Consume only initialized NOPs', '    if (!y2_run(a,ring,&pos,src,slots)) return false;\n')
inp.write_text(s)
gpu.write_text(g)
