"""Dispatch a checked translated SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z56-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z58-final-parts'
library=stage/'libhakios26.dylib'
library_pin='a5589f21862604dd437c80811066d7b837c537d3f880791149f81967aeb6bfa8'
def inputs():
    parts=prior['inputs']()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    parts['manet-z58-cost.inc']=(tools/'manet-z58-cost.inc').read_bytes()
    k='manet-z50-scope.inc'
    edit(k,'struct c50_slot {uintptr_t state;','struct c50_slot {uintptr_t state;uint64_t entered,left;')
    edit(k,';s->tag=t;', ';s->entered=s->left=0;s->tag=t;')
    edit('manet-z23-client.inc','#include "manet-z56-clock.inc"','#include "manet-z58-cost.inc"\n#include "manet-z56-clock.inc"')
    k='manet-z50-dispatch.inc'
    edit(k,'    zc_ref15(block,index);',"""    struct c50_slot *record=(!index && t.task && ZB_GET(zc_group)==2)?c50_slot_for(state):NULL;
    unsigned save=c58_active;
    c58_active=record?(t.desktop?2:1):0;
    if(record)record->entered=c23_time();
    zc_ref15(block,index);
    if(record)record->left=c23_time();
    c58_active=save;""")
    edit(k,'    zc_ref10(v,n,state);',"""    uint64_t start=slot && ZB_GET(zc_group)==2?c23_time():0;
    zc_ref10(v,n,state);
    if(start)c57_elapsed(slot,start,c23_time());""")
    edit('manet-z41-plane.inc','    c54_dump();','    c58_dump();\n    c54_dump();')
    k='manet-z16e-render.inc'
    edit(k,'        unsigned epoch24=', '        uint64_t tick58=c58_begin(); \\\n        unsigned epoch24=')
    edit(k,'        if(epoch24)c24_note(N,sd,n,d,epoch24);','        if(epoch24)c24_note(N,sd,n,d,epoch24); \\\n        c58_end(tick58,N,n);')
    edit(k,'    c28_matrix_impl(dst,src,n,m);','    uint64_t tick58=c58_begin();\n    c28_matrix_impl(dst,src,n,m);\n    c58_end(tick58,5,n);')
    k='manet-z16f-render.inc'
    for i in range(7,10):
        a=f'zf_draw({i-7},zc_ref{i},sd,n,d,f);c36_note({i},sd,d,n,NULL);'
        edit(k,a,'uint64_t tick58=c58_begin();'+a+f'c58_end(tick58,{i},n);')
    edit(k,'static void zc_draw6(', 'static void c58_over(')
    edit(k,'static void zf_dump(', """static void zc_draw6(uint32_t *d,const uint32_t *b,const uint32_t *f,unsigned long n){
    uint64_t tick58=c58_begin();
    c58_over(d,b,f,n);
    c58_end(tick58,6,n);
}
static void zf_dump(""")
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

