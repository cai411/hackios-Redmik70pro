"""Host test of the real z16e row dispatcher using deterministic render and timer doubles."""
from pathlib import Path
import os
from tempfile import TemporaryDirectory
from subprocess import run
from manet_var53c37z16e_log import rows

tools=Path(__file__).resolve().parent
code=r'''
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#define ZB_GET(x) __atomic_load_n(&(x),__ATOMIC_ACQUIRE)
#define ZB_SET(x,v) __atomic_store_n(&(x),(v),__ATOMIC_RELEASE)
#define ZB_ADD(x) __atomic_fetch_add(&(x),1,__ATOMIC_RELAXED)
#define ZB_N 256
#define HAKIOS_TOUCH_DOWN 1
#define HAKIOS_TOUCH_UP 2
#define usleep(n) ((void)0)
#define say printf
typedef struct { void *data; unsigned long height,width,rowBytes; } zb_buf;
static unsigned zb_active=1,split,reference,cost=1,wrong;
static uint64_t tick;
static uint64_t mach_absolute_time(void){return tick++;}
static void zd_split(void){++split;}
static int zb_blend(zb_buf *a,zb_buf *b,zb_buf *o,unsigned f){
    (void)a;(void)b;(void)o;(void)f; return 0;
}
#include "manet-z16e-render.inc"
static void copy(unsigned n,uint32_t *dst){
    for(unsigned j=0;j<n;j++)dst[j]=j;
}
int zd_pixels(const uint8_t *s,unsigned n,uint32_t *dst,unsigned k){
    tick+=cost;
    if(!k && s[48]==2)return -3;
    copy(n,dst);
    if(wrong)dst[0]=999;
    return 1;
}
int zc_matrix(uint32_t *dst,const uint32_t *src,unsigned long n,const float *m){
    (void)src;(void)m;tick+=cost;copy(n,dst);return 1;
}
#define DEF(N) void zc_ref##N(const uint8_t *s,unsigned n,uint32_t *d,unsigned flags){ \
    (void)s;(void)flags;reference++;tick+=20;copy(n,d); }
DEF(0) DEF(1) DEF(2) DEF(3) DEF(4)
void zc_ref5(uint32_t *d,const uint32_t *s,unsigned long n,const float *m){
    (void)s;(void)m;reference++;tick+=20;copy(n,d);
}
void zc_ref6(uint32_t *d,const uint32_t *b,const uint32_t *f,unsigned long n,const uint32_t *m){
    (void)d;(void)b;(void)f;(void)n;(void)m;
}
int main(void){
    uint8_t sd[100]={0};
    uint32_t d[2050]={0};
    zc_accept=127;
    zc_draw0(sd,33,d,0);
    assert(reference==1);
    zd_sampler_fn fs[]={zc_draw0,zc_draw1,zc_draw2,zc_draw3,zc_draw4};
    for(unsigned g=0;g<3;g++){
        if(!g)zc_touch(HAKIOS_TOUCH_DOWN);
        if(g==1)for(int j=0;j<3;j++)zc_touch(HAKIOS_TOUCH_DOWN);
        if(g==2)zc_touch(HAKIOS_TOUCH_UP);
        assert(zc_group==g+1);
        for(unsigned k=0;k<5;k++){
            reference=0; d[33]=0;
            for(int j=0;j<258;j++)fs[k](sd,33,d,0);
            assert(reference==33 && d[32]==32 && !d[33]);
        }
        sd[48]=2;
        for(unsigned i=0;i<65;i++)zc_draw0(sd,17,d,0);
        sd[48]=5;
        for(unsigned n=257;n<=2048;n=n==257?828:n==828?2048:2049){
            reference=0;d[n]=0;
            for(unsigned j=0;j<36;j++)zc_draw0(sd,n,d,0);
            assert(reference==32 && d[n]==0 && d[n-1]==n-1);
        }
        zc_draw0(sd,2049,d,0);
        sd[48]=0;
        reference=0;cost=70;
        for(unsigned j=0;j<40;j++)zc_draw5(d,d,2,NULL);
        assert(reference==40);
        cost=1;
        for(unsigned j=0;j<40;j++)zc_draw5(d,d,256,NULL);
        assert(reference==72);
    }
    zc_draw6(d,d,d,255,NULL);zc_draw6(d,d,d,256,NULL);
    assert(split==1);
    zc_dump();
    zc_group=3;wrong=1;
    zc_draw0(sd,1,d,0);
    assert(!d[0] && zc_reject[0]);
    zc_draw0(sd,33,d,0);
    assert(!d[0] && zd_reasons[2][9].calls==1);
}
'''
if os.name=='posix':
    # Darwin uint64_t uses unsigned long long. Linux x86_64 uses unsigned long.
    code=code.replace('#include "manet-z16e-render.inc"',
                      (tools/'manet-z16e-render.inc').read_text().replace('%llu','%lu'))
with TemporaryDirectory() as folder:
    for cc in (('gcc','clang-21') if os.name=='posix' else ('gcc','clang')):
        binary=Path(folder)/(cc+'.exe')
        run([cc,'-std=c11','-Wall','-Wextra','-Werror','-O2','-I',str(tools),
             '-x','c','-','-o',str(binary)],input=code,text=True,check=True)
        raw=run([binary],text=True,stdout=-1,check=True).stdout
        report=rows(raw)
        assert report['verified'],report.get('error')
        assert report['groups']['gestures']['sampler']['fast']==3411
        assert report['groups']['gestures']['matrix']['fast']==24
        assert report['long_used'] and report['long_rows']['down']['pixels']==8*(257+828+2048)
        print(cc,'warmup, audits, mode fallback, size decisions, mismatch shutdown and counters OK')
