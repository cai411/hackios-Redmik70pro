from pathlib import Path
def attach(parts):
    def edit(name,a,b,count=1):
        k='manet-z'+name+'.inc'
        if parts[k].count(a.encode())!=count:raise ValueError((k,a))
        parts[k]=parts[k].replace(a.encode(),b.encode())
    parts['manet-z76-live.inc']=Path(__file__).with_name('manet-z76-live.inc').read_bytes()
    edit('50-scope','unsigned task,polygon,desktop,sid,serial;', 'unsigned task,polygon,desktop,sid,serial,phase76,scale76;')
    edit('56-clock','static unsigned c56_phase;', 'static unsigned c56_phase,c76_held,c76_skipped;')
    edit('16e-render','c56_arm(downs);','c56_arm(downs);ZB_SET(c76_held,downs);')
    edit('16e-render','    if(type==HAKIOS_TOUCH_UP && downs==4)', '    if(type==HAKIOS_TOUCH_UP)ZB_SET(c76_held,0);\n    if(type==HAKIOS_TOUCH_UP && downs==4)')
    edit('51-history','    if(ZB_GET(c56_phase)==4 && ZB_GET(zc_group)==2)return;', '    if(ZB_GET(c76_held)>=2 || (ZB_GET(c56_phase)==4 && ZB_GET(zc_group)==2))return;',2)
    edit('51-history','    if(ZB_GET(c76_held)>=2 || (ZB_GET(c56_phase)==4 && ZB_GET(zc_group)==2))return;\n    struct c50_tag t=c50_current;\n    uintptr_t off=', '    if(ZB_GET(c76_held)>=2){__atomic_fetch_add(&c76_skipped,n,__ATOMIC_RELAXED);return;}\n    if(ZB_GET(c56_phase)==4 && ZB_GET(zc_group)==2)return;\n    struct c50_tag t=c50_current;\n    uintptr_t off=')
    edit('41-plane','static void c41_dump(void){','#include "manet-z76-live.inc"\nstatic void c41_dump(void){\n    c76_dump();')
    edit('50-dispatch','    c50_current=slot?', '    int live=slot && c76_open(&slot->tag,v,n,state);\n    c50_current=slot?')
    edit('50-dispatch','    if(start)c57_elapsed','    if(live)c76_finish(slot->tag);\n    if(start)c57_elapsed')
    edit('16f-render','    if(ZB_GET(zb_active) && !ZB_GET(zf_reject[3]) && c38_skip', '    if(c50_current.phase76 && !ZB_GET(zf_reject[3]) && c76_span(dst,bg,fg,n))return;\n    if(ZB_GET(zb_active) && !ZB_GET(zf_reject[3]) && c38_skip')
    return parts
