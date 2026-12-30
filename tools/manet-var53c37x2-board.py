"""Keep the worker off performance cores and snapshot phase at request time."""
from pathlib import Path
import sys
board = Path(sys.argv[1])
base = Path.home()/'manet-build/var53c37x1-clean'
p=board/'manet-var53c23-batches.h'
fb=board.parent/'iokit/MiniIOMobileFramebuffer.cpp'
for path in (p,fb):
    assert path.read_bytes()==(base/path).read_bytes(),path

def change(s,k,v):
    assert s.count(k)==1,k
    return s.replace(k,v)

s=p.read_text()
s=change(s,'    int x_cpu=-1;\n#ifdef B53_HOST',"""    int x_cpu=-1;
#ifndef B53_HOST
    extern int hakios_bind_slow_core(unsigned);
    extern void manet_draw_unbind(void);
    x_cpu=hakios_bind_slow_core(1);
#else""")
s=change(s,'    __atomic_store_n(&v_enabled,0,__ATOMIC_RELEASE);',"""    __atomic_store_n(&v_enabled,0,__ATOMIC_RELEASE);
#ifndef B53_HOST
    if (x_cpu>=0) manet_draw_unbind();
#endif""")
# Waiting for work does not access device registers. Both c33_kick and
# c33_wait keep their full device and translation checks, including wraps.
s=change(s,'        if (c22_now()>=limit || !c53_ready(a)) break;',"""        if (c22_now()>=limit) break;
        if (__atomic_load_n(&a->w->latched,__ATOMIC_ACQUIRE)) { safe=false; break; }""")
p.write_text(s)

s=fb.read_text()
s=change(s,'unsigned requestV, appliedV, surfaceV, waitX;', 'unsigned requestV, appliedV, surfaceV, waitX, phaseX;')
s=change(s,'        requestV=manet_v_begin(','''        phaseX=__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE);
        requestV=manet_v_begin(''')
s=change(s,'        if(phase && phase<=9){','''        if (requestV && phaseX>=2 && phaseX<=9) phase=phaseX;
        if(phase && phase<=9){''')
fb.write_text(s)
