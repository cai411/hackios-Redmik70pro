"""Four recommended CPUs during the downward gesture, with separate CA timing."""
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

s=edit(gov.read_text(),'    bool lastL=false;', '''    extern unsigned manet_phase37;
    bool z5last=false;
    bool lastL=false;''')
s=edit(s,'        if(uiL){\n            if(!parked){',r'''        unsigned z5p=__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE);
        bool z5all=parking && all==15 && big==12 && (z5p==8 || z5p==9);
        if(z5all!=z5last){
            printf("manet-z5: expand=%u phase=%u at=%llu\n",(unsigned)z5all,z5p,(unsigned long long)now);
            z5last=z5all;
        }
        if(z5all){
            if(parked){
                sched_perfcontrol_update_recommended_cores(all);
                parked=false;
                park_stat.unparked++;
            }
            calm=0;
        }else if(uiL){
            if(!parked){''')
gov.write_text(s)
s=edit(fb.read_text(),'phaseR <= 7 && prevR','phaseR <= 9 && prevR')
s=edit(s,'phase <= 7 && endPrev','phase <= 9 && endPrev')
fb.write_text(s)
