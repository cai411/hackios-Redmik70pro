"""Temporary recommendation only; leave clock, voltage and thermal policy alone."""
from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'cpufreq.c'
q=d/'input.c'
base=Path.home()/'manet-build/var53c37l-clean'
for f in (p,q):
    assert f.read_bytes()==(base/f).read_bytes()
s=q.read_text()
assert s.count('hakios_touch_last = mach_absolute_time();')==1
q.write_text(s.replace('hakios_touch_last = mach_absolute_time();','__atomic_store_n(&hakios_touch_last,mach_absolute_time(),__ATOMIC_RELAXED);'))
s=p.read_text()
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub('const bool parking = park_wanted',"""extern uint64_t hakios_touch_last;
    uint32_t enableL=0;
    PE_parse_boot_argn("manet_ui_ms",&enableL,sizeof(enableL));
    uint64_t spanL=0;
    if(enableL==300 && all==15 && big==12)nanoseconds_to_absolutetime(300*NSEC_PER_MSEC,&spanL);
    bool lastL=false;
    unsigned transitionsL=0;
    const bool parking = park_wanted""")
sub('if (!parking) {\n\t\t\t/* (no parking:',r"""uint64_t touchL=__atomic_load_n(&hakios_touch_last,__ATOMIC_RELAXED);
        bool uiL=parking && spanL && touchL && (touchL>now || now-touchL<spanL);
        if(uiL!=lastL && transitionsL<12){
            transitionsL++;
            printf("manet-c30: focus37 ui=%u big=%u all=%u at=%llu\n",(unsigned)uiL,big,all,(unsigned long long)now);
        }
        lastL=uiL;
        if(uiL){
            if(!parked){
                sched_perfcontrol_update_recommended_cores(big);
                parked=true;
                park_stat.parks++;
            }
            calm=0;
        }else if (!parking) {
            /* (no parking:""")
p.write_text(s)
