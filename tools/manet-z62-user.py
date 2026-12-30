"""Filter consecutive BGRA taps, isolate drag submissions and measure UI thread CPU."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z61-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z62b-final-parts'
library=stage/'libhakios26.dylib'
library_pin='3ee79a9e2d1bf6d4f77f815b9bfd7082214c191ff602b20df28973104ce69c57'
def inputs():
    parts=prior['inputs']()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    name='manet-z62-sample.inc'
    parts[name]=(tools/name).read_bytes()
    k='manet-z16e-render.inc'
    edit(k,'static unsigned zc_reject[6],zc_accept;', '#include "manet-z62-sample.inc"\nstatic unsigned zc_reject[6],zc_accept;')
    edit(k,'int rc=zd_pixels(sd,n,trial,k);','int rc=c62_sample(sd,n,trial,k,1);')
    edit(k,'rc=zd_pixels(sd,n,dst,k);','rc=c62_sample(sd,n,dst,k,0);')
    edit(k,'        ZB_SET(zc_reject[k],1);','        if(k<=2)ZB_SET(c62_bad,1);\n        ZB_SET(zc_reject[k],1);')
    k='display.c'
    edit(k,'#include <mach/mach_time.h>','#include <mach/mach_time.h>\n#include <time.h>')
    edit(k,'#include "manet-z16f1-client.inc"','static dispatch_queue_t c62_queue;\n#include "manet-z16f1-client.inc"')
    k='manet-z16f1-ready.inc'
    edit(k,'    c23_init();',"""    c62_queue=dispatch_queue_create("manet.drag.blend",
        dispatch_queue_attr_make_with_qos_class(DISPATCH_QUEUE_SERIAL,QOS_CLASS_USER_INTERACTIVE,0));
    c23_init();""")
    edit(k,'    c23_dump();',r"""    say("manet-z62: isolated=%u audit=%u bad=%u aligned=%u horizontal=%u vertical=%u both=%u pixels=%u\n",
        c62_queue!=NULL,ZB_GET(c62_checks),ZB_GET(c62_bad),ZB_GET(c62_used[0]),ZB_GET(c62_used[1]),
        ZB_GET(c62_used[2]),ZB_GET(c62_used[3]),ZB_GET(c62_pixels));
    c23_dump();""")
    edit('manet-z48-spans.inc','dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),NULL,c23_issue)',
        'dispatch_async_f((g==2 && c62_queue)?c62_queue:dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),NULL,c23_issue)')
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

