"""Trace producers at the actual copy boundary and prefer large intermediates."""
from pathlib import Path
import runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z88-routing.py'))['attach'](parts)
    def edit(key,a,b):
        k='manet-z'+key+'.inc'
        if parts[k].count(a.encode())!=1: raise ValueError((k,a))
        parts[k]=parts[k].replace(a.encode(),b.encode())
    parts['manet-z89-source.inc']=(t/'manet-z89-source.inc').read_bytes()
    edit('47-direct','static int c47_copy(', '''static void c89_read(uintptr_t,uintptr_t,const uint32_t *,const uint32_t *,unsigned);
static int c47_copy(''')
    edit('47-direct','    c51_forwarded(source+y*pitch,x,p,d,n);','''    if(ZB_GET(c76_held)>=2)c89_read(source,pitch,p,d,n);
    else c51_forwarded(source+y*pitch,x,p,d,n);''')
    edit('76-live','#include "manet-z87-panel.inc"','#include "manet-z87-panel.inc"\n#include "manet-z89-source.inc"')
    edit('76-live','if(p==4 && t->scale76 && !t->desktop','if(t->scale76 && !t->desktop')
    edit('76-live','        ZB_ADD(c87_skip_scale);return 0;', '''        ZB_ADD(c89_stats[p].scaled_skip);ZB_ADD(c87_skip_scale);return 0;''')
    edit('76-live','    if(!slot || (slot==1 && !t->scale76)', '''    int large_target=slot==1 && !t->desktop && !t->scale76 && t->width>=512 && t->height>=1024 &&
                     ZB_GET(c77_ready[p])>=8 && !ZB_GET(c77_used[p]);
    if(!slot || (slot==1 && !t->scale76 && !large_target)''')
    edit('76-live','    if(t->scale76)ZB_ADD(c77_ready[p]);','''    if(large_target)ZB_ADD(c89_stats[p].priority);
    if(t->scale76)ZB_ADD(c77_ready[p]);''')
    edit('76-live','            C76_ADD(s->cpu,r.n);continue;', '''            c89_save(&t,d,r.n,C89_CPU);C76_ADD(s->cpu,r.n);continue;''')
    edit('76-live','        s->used+=r.n;s->mixed+=r.mix;', '''        c89_save(&t,d,r.n,C89_GPU);
        s->used+=r.n;s->mixed+=r.mix;''')
    edit('76-live','            memcpy(dst+l,fg+l,4*(h-l));','''            memcpy(dst+l,fg+l,4*(h-l));
            if(!t.desktop)c89_save(&t,dst+l,h-l,C89_SAMPLE);''')
    edit('76-live','static void c76_finish(', 'static unsigned c76_finish(')
    edit('76-live','    int ok=0;', '    int ok=0;\n    unsigned used=s->used;')
    edit('76-live','    ZB_SET(c23_gate,0);\n}\nstatic void c76_dump(void){','''    unsigned wrote=s->used!=used;
    ZB_SET(c23_gate,0);
    return wrote;
}
static void c76_dump(void){
    c89_dump();''')
    edit('50-dispatch','    int panel=slot && c87_open(&slot->tag,v,n);','''    /* A validated plain texture already has a direct memcpy. Its
     * completed copy cannot supply an independent alpha operand. */
    int plain=slot && c89_plain(slot->tag,state);
    if(plain && c87_bounds(v,n)){
        unsigned p=ZB_GET(c76_held);
        if(p>=2 && p<=4)ZB_ADD(c89_stats[p].avoid);
    }
    int panel=slot && !plain && c87_open(&slot->tag,v,n);''')
    edit('50-dispatch','int live=slot && !panel && c76_open','int live=slot && !panel && !plain && c76_open')
    edit('50-dispatch','    if(live)c76_finish(slot->tag);','''    unsigned gpu=live?c76_finish(slot->tag):0;
    if(slot && !slot->tag.desktop)c89_done(slot->tag,gpu);''')
    edit('16f-render','    c37_render(dst,bg,fg,n);','''    c37_render(dst,bg,fg,n);
    if(c50_current.phase76 && !c50_current.desktop)c89_save(&c50_current,dst,n,C89_CPU);''')
    edit('16e-render','        c88_copy(d,n,2);c36_note(N,sd,d,n,NULL);','''        if(c50_current.desktop)c88_copy(d,n,2);else if(c50_current.phase76)c89_save(&c50_current,d,n,C89_SAMPLE);c36_note(N,sd,d,n,NULL);''')
    return parts
