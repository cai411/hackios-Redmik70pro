"""Use one blend path for intermediate rows and preserve GPU checks."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z61-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z63-final-parts'
library=stage/'libhakios26.dylib'
library_pin='d532d2cffc1cf12ca7b24933b37a623847709b37d18dc09a4c149ca713f31e3b'
def inputs():
    parts=prior['inputs']()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    name='manet-z63-over.inc'
    parts[name]=(tools/name).read_bytes()
    k='manet-z16f-render.inc'
    edit(k,'static void c58_over(', '#include "manet-z63-over.inc"\nstatic void c58_over(')
    edit(k,'    int track=dst && bg && fg',"""    if(c63_over(dst,bg,fg,n))return;
    int track=dst && bg && fg""")
    edit('manet-z36-client.inc','    if(!c37_left || !d ||', '    if(!c37_left || c61_temporary(ZB_GET(zc_group)) || !d ||')
    edit('manet-z16f1-ready.inc','    c23_dump();',r"""    say("manet-z63: rows=%u fixed=%u audits=%u bad=%u pixels=%u\n",
        ZB_GET(c63_rows),ZB_GET(c63_exact256),ZB_GET(c63_audits),ZB_GET(c63_bad),ZB_GET(c63_pixels));
    c23_dump();""")
    edit('display.c','#include <mach/mach_time.h>','#include <mach/mach_time.h>\n#include <time.h>')
    k='manet-z60-pacing.inc'
    edit(k,'uint64_t start,end,begin,done;', 'uint64_t start,end,begin,done,cpu;')
    edit(k,'    r->start=z23_now();', '    r->start=z23_now();\n    uint64_t t=clock_gettime_nsec_np(CLOCK_THREAD_CPUTIME_ID);')
    edit(k,'    r->end=z23_now();',"""    uint64_t u=clock_gettime_nsec_np(CLOCK_THREAD_CPUTIME_ID);
    r->cpu=(t && u>=t)?(u-t)/1000:UINT64_MAX;
    r->end=z23_now();""")
    edit(k,'        say("manet-z60: event=',r"""        if(r->end-r->start>=1000)
            say("manet-z62: event=%u cpu=%llu\n",i,(unsigned long long)r->cpu);
        say("manet-z60: event=""")
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

