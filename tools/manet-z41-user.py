"""Dispatch a checked 828x1792 SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z40-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z41-parts'
library=stage/'libhakios26.dylib'
library_pin='50414571d64267cdc80eec6c60718bae904a0b67f483d7cfaff0a46de1e15a97'
def inputs():
    parts=prior['inputs']()
    parts['manet-z41-plane.inc']=(tools/'manet-z41-plane.inc').read_bytes()
    def edit(name,key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    edit('manet-z40-state.inc','static void c40_dump(void){','#include "manet-z41-plane.inc"\nstatic void c40_dump(void){\n    c41_dump();')
    edit('manet-z40-context.inc','    zc_ref10(vertices,n,state);','''    int job=c40_token && c41_begin(state,vertices,n);
    zc_ref10(vertices,n,state);
    if(job)c41_finish();''')
    edit('manet-z16f-render.inc','    if(ZB_GET(zb_active) && !ZB_GET(zf_reject[3]) && c38_skip','''    if(ZB_GET(c41_on) && !ZB_GET(zf_reject[3]) && c41_consume(dst,bg,fg,n))return;
    if(ZB_GET(zb_active) && !ZB_GET(zf_reject[3]) && c38_skip''')
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

