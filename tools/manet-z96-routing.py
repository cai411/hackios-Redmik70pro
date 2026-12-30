"""Backfill the tail of sampled strips. Split out-of-range from subtexel misses."""
from pathlib import Path
import runpy
def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z95-routing.py'))['attach'](parts)
    parts['manet-z96-band.inc']=(t/'manet-z96-band.inc').read_bytes()
    key='manet-z82-sample.inc'
    def edit(a,b):
        if parts[key].count(a.encode())!=1:raise ValueError(a)
        parts[key]=parts[key].replace(a.encode(),b.encode())
    edit('#include "manet-z95-select.inc"','#include "manet-z95-select.inc"\n#include "manet-z96-band.inc"')
    edit('int reason=za_plan(&strip,&v,n);','int reason=rank?c96_plan(&strip,&v,n):za_plan(&strip,&v,n);')
    edit('if(rank && row<0)c95.grid++;','''if(rank && row<0){
            c95.grid++;
            int q=(int)v.qy-l->strip.top*256;
            if(q<0 || q>(int)(l->strip.io.height-1)*256)c96.outside++;
            else c96.phase++;
        }else if(rank)c96.hit[j-1]++;''')
    edit('memcpy(dst,out,n*4);s->uses++;s->px+=n;','''memcpy(dst,out,n*4);s->uses++;s->px+=n;
            if(rank){c96.uses[j-1]++;c96.px[j-1]+=n;}''')
    edit('    c95_dump();','    c95_dump();c96_dump();')
    return parts
