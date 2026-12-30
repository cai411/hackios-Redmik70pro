"""Skip exact zero source-over before tracing. Distinguish producer classes."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z37-user.py'))
base=prior['base']
stage=tools.parent/'out/z38-parts'
library=stage/'libhakios26.dylib'
library_pin='5891db0fac9d8835e6a42cb61ee3f3df9992edc1966fa3ea4399c0fbb4bc4667'
def inputs():
    parts=prior['inputs']()
    def edit(name,key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    c='manet-z37-client.inc'
    d='manet-z36-client.inc'
    f='manet-z16f-render.inc'
    edit(c,'static int c37_start(unsigned n){','''static unsigned c38_zero,c38_down,c38_a8,c38_shape,c38_round,c38_pixels,c38_mixed[10];
static const uint32_t c38_blank[828]={0};
static inline int c38_skip(const uint32_t *fg,const uint32_t *bg,uint32_t *dst,unsigned long n){
    /* Only exact all-zero bytes. Alpha alone cannot prove an identity. */
    if(dst!=bg || !bg || !fg || !n || n>828 || fg[0] || fg[n-1] ||
       memcmp(fg,c38_blank,4*n))return 0;
    ZB_ADD(c38_zero);
    __atomic_fetch_add(&c38_pixels,(unsigned)n,__ATOMIC_RELAXED);
    if(ZB_GET(zc_group)==2)ZB_ADD(c38_down);
    return 1;
}
static int c37_start(unsigned n){''')
    edit(c,'        ZB_ADD(c37_fg);','''        ZB_ADD(c37_fg);
        if(f->kind==3 || f->kind==4)ZB_ADD(c38_a8);
        if(f->kind==8)ZB_ADD(c38_shape);
        if(f->kind==9)ZB_ADD(c38_round);
        if(f->kind<10 && c23_overlap(fg,bg,n))ZB_ADD(c38_mixed[f->kind]);''')
    edit(c,'static void c37_dump(void){',r'''static void c37_dump(void){
    say("manet-z38: zero=%u pixels=%u down=%u a8=%u shape=%u rounded=%u\n",
        ZB_GET(c38_zero),ZB_GET(c38_pixels),ZB_GET(c38_down),ZB_GET(c38_a8),ZB_GET(c38_shape),ZB_GET(c38_round));
    say("manet-z38: proj=%u color=%u alpha=%u matrix=%u blend=%u half=%u shape=%u round=%u\n",
        ZB_GET(c38_mixed[0]),ZB_GET(c38_mixed[1])+ZB_GET(c38_mixed[2]),
        ZB_GET(c38_mixed[3])+ZB_GET(c38_mixed[4]),ZB_GET(c38_mixed[5]),
        ZB_GET(c38_mixed[6]),ZB_GET(c38_mixed[7]),ZB_GET(c38_mixed[8]),ZB_GET(c38_mixed[9]));''')
    edit(f,'    int track=dst && bg && fg','''    if(ZB_GET(zb_active) && !ZB_GET(zf_reject[3]) && c38_skip(fg,bg,dst,n))return;
    int track=dst && bg && fg''')
    edit(d,'if((!c37_left && !c32_hint) || !d','if(!c37_left || !d')
    edit('manet-z16e-render.inc','before=(c32_hint || c37_left) && n<=828','before=c37_left && n<=828')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

