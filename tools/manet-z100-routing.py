"""Try contiguous 828 x 1792 intermediate layers before packing small fragments."""
from pathlib import Path
import runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z99-routing.py'))['attach'](parts)
    def edit(key,a,b):
        k='manet-z'+key+'.inc'
        if parts[k].count(a.encode())!=1:raise ValueError((key,a))
        parts[k]=parts[k].replace(a.encode(),b.encode())
    parts['manet-z100-layer.inc']=(t/'manet-z100-layer.inc').read_bytes()
    edit('76-live','#include "manet-z90-upstream.inc"',
         '#include "manet-z90-upstream.inc"\n#include "manet-z100-layer.inc"')
    edit('50-dispatch','    int live=slot && !panel && !plain && c76_open(','''    int whole=slot && !panel && !plain && state && state[0x138]==1 &&
              c100_open(&slot->tag,v,n);
    int live=slot && !panel && !plain && !whole && c76_open(''')
    edit('50-dispatch','    unsigned gpu=live?c76_finish(slot->tag):0;',
         '    unsigned gpu=whole?c100_finish(slot->tag):live?c76_finish(slot->tag):0;')
    edit('16f-render','    if(c50_current.phase76 && !ZB_GET(zf_reject[3]) && c76_span(',
         '''    if(c50_current.phase76==4 && c50_current.polygon &&
       c50_current.polygon==ZB_GET(c100_owner)){
        if(ZB_GET(zf_reject[3]))ZB_SET(c100_abort,1);
        if(c100_span(c50_current,dst,bg,fg,n))return;
    }else if(c50_current.phase76 && !ZB_GET(zf_reject[3]) && c76_span(''')
    edit('76-live','    c89_dump();c90_dump();',r'''    c89_dump();c90_dump();
    say("manet-z100: candidates=%u armed=%u empty=%u peak=%u mixed=%u invalid=%u submitted=%u applied=%u replay=%u stale=%u\n",
        c100.candidates,c100.armed,c100.empty,c100.peak,c100.mixed,c100.invalid,
        c100.submitted,c100.applied,c100.replay,c100.stale);''')
    return parts
