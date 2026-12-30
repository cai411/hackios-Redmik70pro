"""Dispatch a checked translated SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z56-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z57-final-parts'
library=stage/'libhakios26.dylib'
library_pin='abf5f027171ad47be285d05f5e42ac540ccf4f7d308907eb646f92e00028d116'
def inputs():
    parts=prior['inputs']()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    parts['manet-z57-sample.inc']=(tools/'manet-z57-sample.inc').read_bytes()
    k='manet-z50-scope.inc'
    edit(k,'struct c50_slot {uintptr_t state;','struct c50_slot {uintptr_t state;uint64_t entered,left;')
    edit(k,';s->tag=t;', ';s->entered=s->left=0;s->tag=t;')
    k='manet-z47-direct.inc'
    edit(k,'static int c47_copy(', 'static const uint32_t *c57_source(')
    edit(k,'    c51_forwarded(source+y*pitch,x,p,d,n);',"""    return p;
}
static int c47_copy(const uint8_t *info,const uint8_t *sd,unsigned k,unsigned n,uint32_t *d){
    const uint32_t *p=c57_source(info,sd,k,n,d);
    if(!p)return 0;
    unsigned x=c24_word(sd+52)>>16,h=c24_word(info+28);
    c51_forwarded((uintptr_t)p-x*4,x,p,d,n);""")
    k='manet-z46-nearest.inc'
    edit(k,'unsigned plain;', 'unsigned plain,extra;')
    edit(k,'static void c46_nearest(', '#include "manet-z57-sample.inc"\nstatic void c46_nearest(')
    edit(k,'    if(draw->plain){','    if(draw->extra){c57_sample(draw,info,sd,n,d,flags);return;}\n    if(draw->plain){')
    edit(k,'    draw->plain=c47_plain_draw(state);','    draw->plain=c47_plain_draw(state);draw->extra=draw->plain && !c40_token;')
    k='manet-z40-context.inc'
    edit(k,'    int plain=c40_token && c47_plain_draw(state);',"""    int plain=(c40_token || (c40_task && vertices && n>=3 && n<=64 && state &&
              c40_context==c40_ptr(state))) && c47_plain_draw(state);
    if(plain && !c40_token)ZB_ADD(c57_candidates);""")
    k='manet-z50-dispatch.inc'
    edit(k,'    zc_ref15(block,index);',"""    struct c50_slot *record=(!index && t.task && ZB_GET(zc_group)==2)?c50_slot_for(state):NULL;
    if(record)record->entered=c23_time();
    zc_ref15(block,index);
    if(record)record->left=c23_time();""")
    edit(k,'    zc_ref10(v,n,state);',"""    uint64_t start=slot && ZB_GET(zc_group)==2?c23_time():0;
    zc_ref10(v,n,state);
    if(start)c57_elapsed(slot,start,c23_time());""")
    edit('manet-z41-plane.inc','    c54_dump();','    c57_dump();\n    c54_dump();')
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

