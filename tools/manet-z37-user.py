"""Trace intermediate blends outside the final target and reduce hot path probes."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z36-user.py'))
base=prior['base']
stage=tools.parent/'out/z37-parts'
library=stage/'libhakios26.dylib'
library_pin='96dea4f192b97eb1170f85ea984bfbdc2fcbfd2e979fb9e940901953b78ee866'
def inputs():
    parts=prior['inputs']()
    parts['manet-z37-client.inc']=(tools/'manet-z37-client.inc').read_bytes()
    def edit(name,key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    c='manet-z32-client.inc'
    d='manet-z36-client.inc'
    e='manet-z16e-render.inc'
    f='manet-z16f-render.inc'
    edit(d,'static void c36_note(', '#include "manet-z37-client.inc"\nstatic void c36_note(')
    edit(d,'if(!c32_hint || !d','if((!c37_left && !c32_hint) || !d')
    edit(d,'    c36_trace(fg,n);','    c37_target(fg,n);\n    c36_trace(fg,n);')
    edit(d,'    else if(p->kind!=5)ZB_ADD(c36_mask);','    else if(p->kind!=5 && p->kind!=6)ZB_ADD(c36_mask);')
    edit(c,'    c36_dump();','    c37_dump();c36_dump();')
    edit(c,'    uintptr_t addr=(uintptr_t)dst;', '''    uintptr_t addr=(uintptr_t)dst;
    if(c32_hint && addr-c32_hint<3328u*1792 && (c37_probe++&7))return 0;''')
    edit(e,'before=c32_hint && n<=828','before=(c32_hint || c37_left) && n<=828')
    edit(f,'static void zc_draw6(uint32_t *dst','static void c37_render(uint32_t *dst')
    edit(f,'static void zf_dump(void){','''static void zc_draw6(uint32_t *dst,const uint32_t *bg,const uint32_t *fg,unsigned long n){
    int track=dst && bg && fg && n<=828 && c37_start((unsigned)n);
    if(track)c37_before(fg,bg,(unsigned)n);
    c37_render(dst,bg,fg,n);
    if(track){
        c36_note(6,NULL,dst,(unsigned)n,NULL);
        if(track && c37_left)c37_left--;
    }
}
static void zf_dump(void){''')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

