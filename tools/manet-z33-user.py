"""Dense subrectangles of one observed target write interval."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z32-user.py'))
base=prior['base']
stage=tools.parent/'out/z33-parts'
library=stage/'libhakios26.dylib'
library_pin='64b9cd090872d5c179b373592c3a274b38af16834e07cb9de9f1f44869315327'
def inputs():
    parts=prior['inputs']()
    parts['manet-z33-rect.inc']=(tools/'manet-z33-rect.inc').read_bytes()
    def edit(key,value):
        name='manet-z32-client.inc'
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    edit('static void c32_finish(void){','#include "manet-z33-rect.inc"\nstatic void c32_finish(void){')
    edit(' || c32_opaque)return;', ''')return;
    if(c32_opaque){ZB_ADD(c33_opaque);return;}''')
    edit('    if(h<2 || w*h!=c32_n || c32_n<1024 || c23_time()<ZB_GET(c24_touch_until))return;', '''    if(h<2 || c32_n<1024 || c23_time()<ZB_GET(c24_touch_until))return;
    unsigned left=c32_l,top=c32_t;
    if(w*h!=c32_n){
        ZB_ADD(c33_sparse);
        if(c33_choose(&left,&top,&w,&h)<1024)return;
    }
    ZB_ADD(c33_candidates);
    unsigned overlap=0;
    for(unsigned i=0;i<h && !overlap;i++){
        unsigned off=(top+i)*CA23_PITCH+left;
        overlap=c23_overlap(c32_work.f+off,c32_work.b+off,w);
    }
    if(!overlap)return;
    ZB_ADD(c33_overlap);
    if(!c23_begin(c32_group-1,w,h)){ZB_ADD(c33_decline);return;}
    __atomic_fetch_add(&c33_area,w*h,__ATOMIC_RELAXED);''')
    edit('(c32_t+i)*CA23_PITCH+c32_l','(top+i)*CA23_PITCH+left')
    edit('    if(!c23_begin(c32_group-1,w,h))return;\n    c32_block=1;c32_x=c32_l;c32_y=c32_t;', '    c32_block=1;c32_x=left;c32_y=top;')
    edit('static void c32_dump(void){','static void c32_dump(void){\n    c33_dump();')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

