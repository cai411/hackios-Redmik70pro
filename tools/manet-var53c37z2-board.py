"""Stage exactly one scanline from the active HID reader, after x2."""
import sys
from pathlib import Path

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
#include "manet-var53c37z2-row.h"
struct z2_row manet_z2_row;
unsigned manet_z2_state;

static int manet_stage_z2(const struct z2_desc *d)
{
    if (!manet_input_trace || d->magic!=MANET_Z2_MAGIC ||
        d->bytes!=sizeof(manet_z2_row) || !d->row) return EINVAL;
    int pid=proc_selfpid();
    lck_mtx_lock(&touch_lock);
    bool allow=pid>0 && pid==touch_reader;
    lck_mtx_unlock(&touch_lock);
    if (!allow) return EPERM;
    unsigned idle=0;
    if (!__atomic_compare_exchange_n(&manet_z2_state,&idle,5,false,
                                     __ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)) return EBUSY;
    int err=copyin(d->row,&manet_z2_row,sizeof(manet_z2_row));
    if (!err) for(unsigned i=0;i<Z2_N;i++){
        if(!z2_valid(manet_z2_row.uv[i])) {err=EINVAL;break;}
    }
    __atomic_store_n(&manet_z2_state,err ? 4u : 1u,__ATOMIC_RELEASE);
    return err;
}
""")
s=insert(s,'    static unsigned reports,probes;',"""    if (cmd==_IOW('H',40,struct z2_desc))
        return manet_stage_z2((const struct z2_desc *)data);
""")
g=insert(gpu.read_text(),'static bool c29_run(','''
#include "manet-var53c37z2-row.h"
#include "manet-var53c37z2-shadow.h"
''')
g=insert(g,'    /* Consume only initialized NOPs', '    if (!z2_run(a,ring,&pos,src,slots[0])) return false;\n')
inp.write_text(s)
gpu.write_text(g)
