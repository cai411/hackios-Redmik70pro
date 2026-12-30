"""Extend z80 with a bounded first-pan transaction probe."""
from pathlib import Path
import runpy


def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z80-routing.py'))['attach'](parts)
    del parts['manet-z80-cc.inc']
    parts['manet-z81-cc.inc']=(t/'manet-z81-cc.inc').read_bytes()
    key='manet-z60-pacing.inc'
    def edit(a,b):
        if parts[key].count(a.encode())!=1:raise ValueError(a)
        parts[key]=parts[key].replace(a.encode(),b.encode())
    edit('manet-z80-cc.inc','manet-z81-cc.inc')
    edit('static void c60_flush(void *arg){\n    (void)arg;\n    c60_queued=0;', '''static void c81_try_flush(void){''')
    edit('static void c60_event(id obj,SEL cmd,id event){','''static void c60_flush(void *arg){
    (void)arg;c60_queued=0;c81_try_flush();
}
/* Main thread only. Finish UIKit dispatch before requesting a single
 * implicit flush. Preserve any async request and its original deadline. */
static uint64_t c81_first,c81_return,c81_begin,c81_done;
static unsigned c81_depth,c81_event,c81_status,c81_pending;
static void c81_start_event(void);
static void c81_end_event(struct c60_row *r);
static int c81_after_event(struct c60_row *r){
    if(c81_depth || !c81_first || c81_status || c60_closed ||
       c81_first<r->start || c81_return<c81_first || c81_return>r->end)return 0;
    c81_event=c60_n-1-((c60_n-1-(unsigned)(r-c60_rows))&127u);
    c81_pending=c60_queued;
    c81_status=1;
    if(c81_return-c81_first<16667 || !c60_tx || !z23_link || !z23_clock.active ||
       r!=c60_rows+((c60_n-1)&127) || !c60_due(r->end,c60_last,r->end,c60_slow))return 0;
    c81_status=2;
    c81_try_flush();
    c81_begin=r->begin;c81_done=r->done;
    if(c81_begin)c81_status=3;
    return c81_begin!=0;
}
static void c60_event(id obj,SEL cmd,id event){''')
    edit('    r->start=z23_now();','    if(!c81_depth++)c81_start_event();r->start=z23_now();')
    edit('    if(c60_tx && z23_clock.active && !c60_queued', '''    if(!--c81_depth)c81_end_event(r);
    if(c81_after_event(r))return;
    if(c60_tx && z23_clock.active && !c60_queued''')
    return parts
