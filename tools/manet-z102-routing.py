"""Route short alpha tails with their layer and verify the clipped rectangle."""
from pathlib import Path
import runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z101-routing.py'))['attach'](parts)
    def edit(key,a,b):
        key='manet-z'+key+'.inc'
        if parts[key].count(a.encode())!=1:raise ValueError((key,a))
        parts[key]=parts[key].replace(a.encode(),b.encode())
    def live(a,b):
        edit('76-live',a,b)
    anchor='#include "manet-z100-layer.inc"'
    live(anchor,anchor+'\n'+(t/'manet-z102-coverage.inc').read_text())
    anchor='    c90_start(t,p,(unsigned)now,pair);'
    live(anchor,anchor+'\n    if(c90_phase)c102_open(t,v,n);')
    live('    unsigned l=0,h=n;', '    unsigned l=0,h=n,small=0;')
    live('    if(h-l>=32){', '    if(h-l>=32 || (live && c90_phase)){')
    live('if(!live || row->num==12 || h-l<16)goto out;',
         'if(!live || row->num==12 || (h-l<16 && !c90_phase))goto out;')
    live('    done=1;\ntrim:', '    done=1;if(h-l<16)small=h-l;\ntrim:')
    live('    if(row)ZB_SET(row->lock,0);',
         '    if(row && done && c90_phase)c102_row_done(t.polygon,x,y,n,small);\n    if(row)ZB_SET(row->lock,0);')
    anchor='    c90_close(t,s->used-used,s->mixed-mixed,ok,issued93);'
    live(anchor,'    if(c90_phase && issued93)c102_join(t,s->used-used,s->mixed-mixed,ok);\n'+anchor)
    live('c101_dump();','c101_dump();c102_dump();')
    anchor='    if(ZB_GET(zb_active) && !ZB_GET(zf_reject[3]) && c38_skip(fg,bg,dst,n))return;'
    edit('16f-render',anchor,'''    if(c50_current.polygon && c50_current.polygon==ZB_GET(c76_owner) && c90_phase)
        ZB_SET(c102_bad,1);
'''+anchor)
    return parts
