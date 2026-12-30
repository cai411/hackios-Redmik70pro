"""Keep big CPU preference during the downward gesture, with separate CA timing."""
from pathlib import Path
import sys

board=Path(sys.argv[1])
gov=board/'cpufreq.c'
fb=board.parent/'iokit/MiniIOMobileFramebuffer.cpp'
for p in (gov,fb):
    if p.read_bytes()!=(Path.home()/'manet-build/var53c37z4a-clean/hk/drivers'/p.parent.name/p.name).read_bytes():
        raise ValueError(p)

def edit(s,old,new):
    if s.count(old)!=1: raise ValueError(old)
    return s.replace(old,new)

s=edit(fb.read_text(),'phaseR <= 7 && prevR','phaseR <= 9 && prevR')
s=edit(s,'phase <= 7 && endPrev','phase <= 9 && endPrev')
s=edit(s,'    if (want==pinned) return;',r'''    unsigned z5p=__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE);
    if(z5p==8 || z5p==9){
        if (!index && want) {
            static bool reportedZ5;
            if (!reportedZ5) {
                reportedZ5=true;
                IOLog("manet-z5a: retain big preference phase=%u\n",z5p);
            }
        }
        want=false;
    }
    if (want==pinned) return;''')
fb.write_text(s)
