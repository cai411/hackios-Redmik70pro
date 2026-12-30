"""Start real submissions in the final 100 ms of phase 1 without moving DOWN."""
from pathlib import Path
import sys

board=Path(sys.argv[1])
gpu=board/'manet-var53c23-batches.h'
touch=board/'goodix.c'
for p in (gpu,touch):
    if p.read_bytes()!=(Path.home()/'manet-build/var53c37z4-clean/hk/drivers/board'/p.name).read_bytes():
        raise ValueError(p)

def edit(s,old,new):
    if s.count(old)!=1: raise ValueError(old)
    return s.replace(old,new)

s=edit(touch.read_text(),'unsigned manet_phase37,manet_frames37;',
       'unsigned manet_phase37,manet_frames37,manet_z4a_prime;')
s=edit(s,'            }else if(arm37 && ms>=due37){',r'''            }else if(arm37 && !seq37 && !step37 && ms<due37 && ms+100>=due37){
                if(!__atomic_exchange_n(&manet_z4a_prime,1,__ATOMIC_RELEASE))
                    printf("manet-z4a: prime ms=%u due=%u at=%llu\n",ms,due37,(unsigned long long)micros_now());
            }else if(arm37 && ms>=due37){''')
touch.write_text(s)
s=edit(gpu.read_text(),'    if (__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE) < 2) return 0;',
'''    extern unsigned manet_z4a_prime;
    unsigned phase4a=__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE);
    if (!phase4a || (phase4a==1 && !__atomic_load_n(&manet_z4a_prime,__ATOMIC_ACQUIRE))) return 0;''')
gpu.write_text(s)
