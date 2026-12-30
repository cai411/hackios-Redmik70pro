"""Bound input-driven CA wake and flush work and retire per-row profiling."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z59-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z60-final-parts'
library=stage/'libhakios26.dylib'
library_pin='f552956d1d56a548ed76b86a54a7c34a7659ea7bcb957d34d0a702b56007b6fb'
def inputs():
    parts=prior['inputs']()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    for name in ('manet-z60-pacing.h','manet-z60-pacing.inc'):
        parts[name]=(tools/name).read_bytes()
    k='manet-z23-link.inc'
    edit(k,'#include "manet-z24-link-log.inc"','#include "manet-z60-pacing.inc"\n#include "manet-z24-link-log.inc"')
    edit('manet-z24-link-log.inc','    z24_log.open=z23_link!=nil;','    c60_report();\n    z24_log.open=z23_link!=nil;')
    k='display.c'
    edit(k,'static struct zd_hid zd_events[8],c59_moves[64];',"""static struct zd_hid zd_events[8],c59_moves[64];
static uint64_t c60_input;
static unsigned c60_wake_installed,c60_asked,c60_early,c60_saved;""")
    edit(k,'if(delivered23 || t.type==HAKIOS_TOUCH_UP)',"""if(delivered23 || t.type==HAKIOS_TOUCH_UP)
                __atomic_store_n(&c60_input,t.type==HAKIOS_TOUCH_UP ? 0 : micros(read_at),__ATOMIC_RELEASE);
            if(delivered23 || t.type==HAKIOS_TOUCH_UP)""")
    edit(k,'    if(!strcmp(nameL,"sb"))z23_listen();','    if(!strcmp(nameL,"sb")){c60_install_input();z23_listen();}\n    else if(!strcmp(nameL,"bb"))c60_install_wake();')
    edit('manet-z16f1-ready.inc','    c23_dump();',r"""    say("manet-z60: wake=%u asked=%u early=%u requested_us=%u\n",
        ZB_GET(c60_wake_installed),ZB_GET(c60_asked),ZB_GET(c60_early),ZB_GET(c60_saved));
    c23_dump();""")
    # Preserve polygon timing and all GPU audits. Disable per-row statistics
    # and their temporary copies on every worker, including callback zero.
    k='manet-z50-dispatch.inc'
    edit(k,'    if(record)c59_chain.stage=0;\n','')
    edit(k,'    unsigned save=c58_active;\n    c58_active=record?(t.desktop?2:1):0;\n','')
    edit(k,'    c58_active=save;\n','')
    k='manet-z58-cost.inc'
    i=parts[k].index(b'static _Thread_local unsigned c58_active;')
    j=parts[k].index(b'static void c58_dump(')
    parts[k]=parts[k][:i]+b"""static inline uint64_t c58_begin(void){return 0;}
static inline void c58_end(uint64_t at,unsigned op,unsigned long n){}
"""+parts[k][j:]
    i=parts[k].index(b'        for(unsigned k=0;k<10;')
    parts[k]=parts[k][:i]+b'    }\n}\n'
    edit('manet-z41-plane.inc','    c59_dump();',r"""    say("manet-z60: row_profile=0 chain_copy=0\n");
    c59_dump();""")
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

