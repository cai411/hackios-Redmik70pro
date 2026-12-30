"""Exercise z16f dispatch, exact-value cache and path-local shutdown with mock rows."""
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
import os
tools=Path(__file__).resolve().parent
base=(tools/'manet-z16e-render-test.py').read_text().split("code=r'''")[1].split('int main(void)')[0]
base=base.replace('#include "manet-z16e-render.inc"',r'''
static unsigned zb_accel=1;
static bool zb_lock(unsigned *x){if(*x)return false; *x=1;return true;}
static bool zb_partial(const void *x,const void *y,unsigned n){
    uintptr_t a=(uintptr_t)x,b=(uintptr_t)y;
    return a!=b && (a>b?a-b:b-a)<n;
}
#include "manet-z16f-render.inc"
''')
base=base.replace('(void)d;(void)b;(void)f;(void)n;(void)m;', '(void)b;(void)f;(void)m;reference++;tick+=20;copy(n,d);')
code=base+r'''
DEF(7) DEF(8) DEF(9)
void zf_over(const uint8_t *a,const uint8_t *b,uint8_t *d,unsigned n){
    (void)a;(void)b;copy(n,(uint32_t*)d);tick+=cost;
}
int zf_half(const uint8_t *sd,unsigned n,uint32_t *d){
    return zd_pixels(sd,n,d,0);
}
int zf_distance(const struct zf_mask *q,unsigned n,uint32_t *d,unsigned rounded){
    assert(q->p[0]==3.5 && q->step[1]==-0.25);
    assert(q->shape[2]==0 && q->shape[7]==9 && q->shape[10]==(rounded?7:0));
    tick+=cost;copy(n,d);if(wrong)d[n-1]^=1;
    return 1;
}
int main(void){
    uint32_t out[2049]={0};
    uint8_t sd[112]={0};
    float p[12]={0},delta[12]={0},shape[24]={0};
    float *a=p,*b=delta,*c=shape;
    p[10]=3.5f;delta[11]=-.25f;shape[19]=9;shape[22]=7;
    memcpy(sd+16,&a,8);memcpy(sd+24,&b,8);memcpy(sd+104,&c,8);
    sd[8]=1;sd[48]=5;
    zc_accept=127;zf_accept=7;
    zc_draw0(sd,8,out,0);zc_draw1(sd,8,out,0);zc_draw2(sd,8,out,0);
    zc_draw3(sd,8,out,0);zc_draw4(sd,8,out,0);zc_draw5(out,out,8,NULL);
    assert(reference==6);
    zc_touch(HAKIOS_TOUCH_DOWN);
    zd_sampler_fn fs[]={zc_draw7,zc_draw8,zc_draw9};
    for(unsigned k=0;k<3;k++){
        reference=0;
        for(unsigned i=0;i<262;i++)fs[k](sd,256,out,0);
        struct zf_bin *t=&zf_ops[0][k][2];
        assert(out[255]==255 && !out[256] && t->row.verify==33 && !t->row.bad);
        if(k){
            assert(t->hits==228 && t->hit_checks==1 && t->miss==1);
            /* Same hash, distinct geometry and clipping bounds. */
            sd[84]++;fs[k](sd,256,out,0);assert(t->miss==2);
            shape[19]=9;shape[15]++;fs[k](sd,256,out,0);assert(t->miss==3);
            sd[8]=8;fs[k](sd,256,out,0);sd[8]=1;assert(t->row.skipped==1);
        }else assert(!t->hits && !t->probe && reference==33);
    }
    for(int i=0;i<268;i++)zc_draw6(out,out,out,147,NULL);
    assert(zf_ops[0][3][2].row.verify==33 && out[146]==146);
    for(int i=0;i<3;i++)zc_touch(HAKIOS_TOUCH_DOWN);
    for(int i=0;i<36;i++)zc_draw9(sd,828,out,0);
    assert(!zf_ops[1][2][3].hits && out[827]==827);
    zc_touch(HAKIOS_TOUCH_UP);
    for(int i=0;i<36;i++)zc_draw8(sd,127,out,0);
    assert(zf_ops[2][1][2].hits>0);
    zf_dump();zc_dump();
    zc_group=3;wrong=1;zc_draw9(sd,55,out,0);
    assert(zf_reject[2] && !zf_reject[1] && out[54]==54);
    zc_draw9(sd,55,out,0);
    assert(zf_ops[2][2][1].row.skipped==1);
    puts("geometry alias checks, short alpha, grouped audit, cache and mismatch shutdown OK");
}
'''
assert os.name=='posix'
code=code.replace('#include "manet-z16f-render.inc"',(tools/'manet-z16f-render.inc').read_text())
code=code.replace('#include "manet-z16e-render.inc"',(tools/'manet-z16e-render.inc').read_text())
code=code.replace('%llu','%lu')
with TemporaryDirectory() as tmp:
    for cc in ('gcc','clang-21'):
        binary=Path(tmp)/cc
        run([cc,'-O2','-std=c11','-I',str(tools),'-Wall','-Wextra','-Werror',
             '-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie',
             '-x','c','-','-o',str(binary)],input=code,text=True,check=True)
        run([binary],check=True)
