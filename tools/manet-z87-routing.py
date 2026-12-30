"""Retain z85 appearance semantics and the z82 sampler. Add live panel spans."""
from pathlib import Path
import runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z86-routing.py'))['attach'](parts)
    def edit(k,a,b):
        k='manet-z'+k+'.inc'
        if parts[k].count(a.encode())!=1:raise ValueError((k,a))
        parts[k]=parts[k].replace(a.encode(),b.encode())
    del parts['manet-z86-focus.inc']
    parts['manet-z87-cc.inc']=parts.pop('manet-z86-cc.inc')
    parts['probe25.m']=parts['probe25.m'].split(b'\nvoid manet_z86_finally(')[0]
    for name in ('manet-z87-focus.inc','manet-z87-panel.inc'):
        parts[name]=(t/name).read_bytes()
    edit('60-pacing','manet-z86-cc.inc','manet-z87-cc.inc')
    edit('87-cc','manet-z86-focus.inc','manet-z87-focus.inc')
    edit('87-cc','''    if(c84_root && c86_target(1,c85_interactive,c85_phase,c60_closed,
                              object_getClass(obj)==c86_glass,c86_inside))
        c86_layout_glass(obj,cmd,c84_op23_orig);
    else c84_op23_orig(obj,cmd);''','''    uint64_t glass=(c84_root && c85_interactive && !c85_phase && !c60_closed &&
                    object_getClass(obj)==c86_glass)?z23_now():0;
    c84_op23_orig(obj,cmd);
    if(glass){c86_layout++;c86_glass_us+=z23_now()-glass;}''')
    edit('76-live','static int c76_geometry(', '#include "manet-z87-panel.inc"\nstatic int c76_geometry(')
    edit('76-live','    if(ZB_GET(c41_on) || ZB_GET(s->jobs)>=16', '''    /* Stop reserving the shared queue for a long string of tiny
     * transformed layers. Still sample one in sixteen until one pays off. */
    if(p==4 && t->scale76 && !t->desktop && ZB_GET(c77_ready[p])>=8 &&
       !ZB_GET(c77_used[p]) && (ZB_GET(c77_scaled[p])&15)){
        ZB_ADD(c87_skip_scale);return 0;
    }
    if(ZB_GET(c41_on) || ZB_GET(s->jobs)>=16''')
    edit('76-live','    while(l<h && !fg[l])l++;','''    if(!fg[0])while(h-l>=16 && !memcmp(fg+l,c77_blank,64))l+=16;
    if(l<h && !fg[h-1])while(h-l>=16 && !memcmp(fg+h-16,c77_blank,64))h-=16;
    while(l<h && !fg[l])l++;''')
    edit('50-dispatch','    int live=slot && c76_open','    int panel=slot && c87_open(&slot->tag,v,n);\n    int live=slot && !panel && c76_open')
    edit('50-dispatch','    if(live)c76_finish','    if(panel)c87_finish(slot->tag);\n    if(live)c76_finish')
    edit('16f-render','    if(c50_current.phase76 &&', '''    if(c50_current.desktop && ZB_GET(c87_owner) && !ZB_GET(zf_reject[3]) && c87_span(dst,bg,fg,n))return;
    if(c50_current.phase76 &&''')
    edit('41-plane','    c76_dump();','    c76_dump();c87_dump();')
    return parts
