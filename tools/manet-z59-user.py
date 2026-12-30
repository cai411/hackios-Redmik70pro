"""Dispatch a checked translated SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z58-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z59-final-parts'
library=stage/'libhakios26.dylib'
library_pin='ceb2f424935088d01444ae4e34929323a2ab212ffdebfa4fa7cf44bfe1cd08d1'
def inputs():
    parts=prior['inputs']()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    parts['manet-z59-cache.inc']=(tools/'manet-z59-cache.inc').read_bytes()
    edit('manet-z23-client.inc','#include "manet-z58-cost.inc"','#include "manet-z58-cost.inc"\n#include "manet-z59-cache.inc"')
    edit('manet-z41-plane.inc','    c58_dump();','    c59_dump();\n    c58_dump();')
    k='manet-z16e-render.inc'
    edit(k,'        c58_end(tick58,N,n);','        c58_end(tick58,N,n);if(tick58)c59_sample(N,d,n);')
    edit(k,'    c28_matrix_impl(dst,src,n,m);',"""    if(tick58)c59_input(src,n);
    if(!ZB_GET(zc_reject[5]) && c23_window() && ZB_GET(zc_group)==2)
        c59_matrix(dst,src,n,m,c28_matrix_impl);
    else c28_matrix_impl(dst,src,n,m);
    if(tick58)c59_output(dst,n);""")
    k='manet-z16f-render.inc'
    for i in range(7,10):
        edit(k,f'c58_end(tick58,{i},n);',f'c58_end(tick58,{i},n);if(tick58)c59_sample({i},d,n);')
    edit(k,'    c58_over(d,b,f,n);','    if(tick58)c59_mix(f,n);\n    c58_over(d,b,f,n);')
    edit('manet-z50-dispatch.inc','    c58_active=save;', '    if(record)c59_chain.stage=0;\n    c58_active=save;')
    k='display.c'
    edit(k,'static struct zd_hid zd_events[8];','static struct zd_hid zd_events[8],c59_moves[64];\nstatic unsigned c59_move_count;')
    edit(k,'        if (ok && read_at && t->finger == 9 &&',"""        if(ok && read_at && t->finger==9 && t->type==HAKIOS_TOUCH_MOVE && downE==4 && upE==3){
            unsigned i=__atomic_fetch_add(&c59_move_count,1,__ATOMIC_RELAXED);
            if(i<64){
                struct zd_hid *e=&c59_moves[i];
                e->posted=t->time;e->read_at=read_at;e->start=before;e->end=after;
                __atomic_store_n(&e->valid,1,__ATOMIC_RELEASE);
            }
        }
        if (ok && read_at && t->finger == 9 &&""")
    edit('manet-z16f1-ready.inc','    c23_dump();',r"""    for(unsigned i=0;i<64;i++){
        const struct zd_hid *e=&c59_moves[i];
        if(timebase.denom && __atomic_load_n(&e->valid,__ATOMIC_ACQUIRE))
            say("manet-z59: move=%u posted=%llu read=%llu start=%llu end=%llu\n",i,
                micros(e->posted),micros(e->read_at),micros(e->start),micros(e->end));
    }
    c23_dump();""")
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

