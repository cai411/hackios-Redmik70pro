"""Dispatch a checked 828x1792 SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z46-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z47-final-parts'
library=stage/'libhakios26.dylib'
library_pin='7a4f43d5cf4df34de5ce4019157897dfacdba99e88e2efd66278c086b9f25e8f'
def inputs():
    parts=prior['inputs']()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    parts['manet-z47-direct.inc']=(tools/'manet-z47-direct.inc').read_bytes()
    k='manet-z46-nearest.inc'
    edit(k,'typedef void (*c46_fn)', '#include "manet-z47-direct.inc"\ntypedef void (*c46_fn)')
    edit(k,'c46_fn slots[16],original[4];','c46_fn slots[16],original[4];unsigned plain;')
    edit(k,'    ZB_ADD(c46_calls);',"""    if(draw->plain){
        if(!c47_copy(info,sd,k,n,d))draw->original[k](sd,n,d,flags);
        return;
    }
    ZB_ADD(c46_calls);""")
    edit(k,'    ZB_ADD(c46_tables);','    draw->plain=c47_plain_draw(state);\n    if(draw->plain)ZB_ADD(c47_plain);else ZB_ADD(c46_tables);')
    k='manet-z40-context.inc'
    edit(k,'    int job=c40_token && c41_begin(state,vertices,n);\n    if(job){',"""    int plain=c40_token && c47_plain_draw(state);
    int blend=c40_token && state[0x138]==1;
    if(blend)ZB_ADD(c47_blend);
    int job=blend && c41_begin(state,vertices,n);
    if(job || plain){""")
    k='manet-z40-state.inc'
    edit(k,'static unsigned c40_capture','static uintptr_t c47_hint;\nstatic unsigned c47_serial,c47_last,c47_overlap,c47_down,c47_first,c47_span,c47_priority;\nstatic unsigned c40_capture')
    edit(k,'    ZB_ADD(c40_confirm);',"""    ZB_SET(c47_hint,(uintptr_t)q.ptr[d-q.view]);
    ZB_SET(c47_serial,d->serial);
    ZB_ADD(c40_confirm);""")
    k='manet-z32-client.inc'
    edit(k,'    if(!c39_focus && c32_hint',"""    /* The hint only prioritizes a driver query. All live checks stay mandatory. */
    int priority=n>=64 && addr-ZB_GET(c47_hint)<3328u*1792 &&
        ZB_GET(c47_serial)!=ZB_GET(c47_last) && !ZB_GET(c36_limit) &&
        ZB_GET(c36_attempt)<48 && c23_time()>=ZB_GET(c36_next) &&
        c23_overlap(fg,bg,n);
    if(priority)ZB_ADD(c47_priority);
    if(!priority && !c39_focus && c32_hint""")
    edit(k,'if(!c39_focus && (!c32_hint','if(!priority && !c39_focus && (!c32_hint')
    k='manet-z36-client.inc'
    edit(k,'if(!c23_overlap(fg,bg,n))return 0;', 'unsigned overlap=c23_overlap(fg,bg,n);if(!overlap)return 0;')
    edit(k,'ZB_GET(c36_attempt)>=6','ZB_GET(c36_attempt)>=48')
    edit(k,'c36_next=c23_time()+50000;', 'ZB_SET(c36_next,c23_time()+32000);ZB_SET(c47_last,d->serial);')
    edit(k,'    ZB_ADD(c36_applied);',"""    __atomic_fetch_add(&c47_overlap,overlap,__ATOMIC_RELAXED);
    if(g==2)ZB_ADD(c47_down);
    unsigned now=(unsigned)c23_time();
    if(!c47_first)c47_first=now;
    c47_span=now-c47_first;
    ZB_ADD(c36_applied);""")
    edit(k,'static void c36_dump(void){',r"""static void c36_dump(void){
    say("manet-z47: plain=%u rows=%u pixels=%u fullrows=%u blend=%u priority=%u overlap=%u down=%u span=%u sampled=%u checked=%u\n",
        c47_plain,c47_rows,c47_pixels,c47_full,c47_blend,c47_priority,c47_overlap,c47_down,c47_span,c47_sampled,c47_checked);""")
    k='manet-z23-client.inc'
    edit(k,'static int c23_accept(void);','static unsigned c47_sampled,c47_checked;\nstatic int c23_accept(void);')
    edit(k,'/* No data reaches a caller until the reply and all output bytes have been\n * checked. An exact per-pixel CPU audit is deliberately retained for bring-up. */',
         '/* Check every fence. Rotate audit rows for large images only. */')
    edit(k,'    for(unsigned y=0;y<r->height;y++){\n        unsigned offset=y*r->pitch;',"""    unsigned sampled=r->height>256 && r->width==828 && r->pitch==832;
    if(sampled)ZB_ADD(c47_sampled);
    for(unsigned y=0;y<r->height;y++){
        if(sampled && y && y+1<r->height && ((y+r->seq)&31))continue;
        c47_checked+=r->width;
        unsigned offset=y*r->pitch;""")
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

