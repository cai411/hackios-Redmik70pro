"""Dispatch a checked 828x1792 SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z41-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z46-final-parts'
library=stage/'libhakios26.dylib'
library_pin='3cfa9d35f00cf334180e34f716d5528b1f874cca8edef4518799ad15b5312ad6'
def inputs():
    parts=prior['inputs']()
    parts['manet-z41-plane.inc']=(tools/'manet-z44-plane.inc').read_bytes()
    # Leave the second slow-job allowance for a real polygon.
    k='manet-z23-client.inc'
    parts[k]=base['once'](parts[k],b'c23_sent>=(group==1?20:64)',b'c23_slow || c23_rows>=2*C23_ROWS')
    k='manet-z16e-render.inc'
    key=b'zd_sample(N,zc_ref##N,sd,n,d,flags);'
    parts[k]=base['once'](parts[k],key,b'if(!ZB_GET(c41_on) || ZB_GET(zc_reject[N]) || !c44_copy(N,sd,n,d))'+key)
    parts['manet-z46-nearest.inc']=(tools/'manet-z46-nearest.inc').read_bytes()
    k='manet-z41-plane.inc'
    key=b'static void c41_dump(void){'
    parts[k]=base['once'](parts[k],key,b'#include "manet-z46-nearest.inc"\n'+key+b"""
    say("manet-z46: tables=%u mode=%u blend=%u calls=%u direct=%u same=%u pixels=%u n0=%u n1=%u n2=%u n3=%u\\n",
        c46_tables,c46_mode,c46_blend,c46_calls,c46_direct,c46_same,c46_pixels,c46_modes[0],c46_modes[1],c46_modes[2],c46_modes[3]);""")
    k='manet-z40-context.inc'
    key=b'    zc_ref10(vertices,n,state);'
    parts[k]=base['once'](parts[k],key,b"""    if(job){
        struct c46_draw draw;
        size_t len=0;
        uintptr_t cache=(uintptr_t)_dyld_get_shared_cache_range(&len);
        zc_ref10(vertices,n,cache && len>=0x4700000?c46_prepare(&draw,state,cache):state);
    }else zc_ref10(vertices,n,state);""")
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

