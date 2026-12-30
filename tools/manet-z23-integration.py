"""Run staged image and span clients through the emitted z23 A2D commands.
No device is contacted. The simulated driver implements Q8 source-over.
"""
from pathlib import Path
import runpy,subprocess,tempfile
tools=Path(__file__).resolve().parent
stage=tools.parent/'out/z23-parts'
for name,data in runpy.run_path(str(tools/'manet-z23-user.py'))['inputs']().items():
    assert (stage/name).read_bytes()==data,name
kernel=runpy.run_path(str(tools/'manet-z23-host.py'))['code'].split('static enum fault fatal_case;')[0]
kernel+=r"""
int submit(struct ca23_req *r){
    assert(ca23_valid(r));
    reference=make_req(r->width,r->height,r->height);
    reference.tag=r->tag;
    size_t n=4*r->height*r->pitch;
    memcpy(src22,(void*)(uintptr_t)r->front,n);
    memcpy(back23,(void*)(uintptr_t)r->back,n);
    struct ca23_req local=*r;
    local.front=(uintptr_t)src22;local.back=(uintptr_t)back23;local.output=(uintptr_t)out22;
    active=1;over23=1;
    int ok=manet_ca23_submit(&local);active=0;
    assert(ok && !ca22_state);
    memcpy((void*)(uintptr_t)r->output,out22,n);
    r->seq=local.seq;r->fence=local.fence;
    return 0;
}
extern void drive(void);
int main(void){
    assert(d30_map());d30_available=1;manet_phase37=8;
    drive();assert(!ca22_submitted && ca23_done==ca23_submitted && ca23_done==6);
    manet_ca22_dump();
    d30_unmap();free((void*)memory);
}
"""
client=r"""
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/types.h>
#include <string.h>
#include <unistd.h>
#include "manet-z23-abi.h"
typedef struct {void *data;unsigned long height,width,rowBytes;} zb_buf;
#define ZB_GET(x) __atomic_load_n(&(x),__ATOMIC_ACQUIRE)
#define ZB_SET(x,v) __atomic_store_n(&(x),(v),__ATOMIC_RELEASE)
#define ZB_ADD(x) __atomic_fetch_add(&(x),1,__ATOMIC_RELAXED)
static unsigned zd_fd=9,zc_group=1,zb_active=1,zb_bad,zf_deadline,fault;
static uint32_t *mutate;
static void (*pending)(void*);
static uint64_t stamp;
static uint64_t mach_absolute_time(void){return ++stamp;}
static uint64_t micros(uint64_t t){return t;}
#define dispatch_async_f(q,p,f) do{assert(!pending);pending=(f);}while(0)
#define say printf
#define usleep(t) ((void)0)
#define ZB_ORIG(a,b,o,f) (-9)
extern int submit(struct ca23_req *);
static int io(int fd,unsigned long k,struct ca23_req *r){
    assert(fd==9 && k==_IOWR('H',51,struct ca23_req));
    assert(!submit(r));
    if(fault==1)r->fence++;
    if(fault==2)((uint32_t*)(uintptr_t)r->output)[0]^=1;
    if(mutate)*mutate^=1;
    return 0;
}
#define ioctl io
static uint32_t oracle(uint32_t f,uint32_t b){
    unsigned result=0;
    for(unsigned k=0;k<32;k+=8){
        unsigned s=((f>>k)&255)+(((b>>k)&255)*(255-(f>>24))+127)/255;
        result|=(s>255?255:s)<<k;
    }
    return result;
}
static int zf_candidate(const void *p){return 1;}
static void zf_over(const uint8_t *a,const uint8_t *b,uint8_t *d,unsigned n){
    for(unsigned j=0;j<n;j++)((uint32_t*)d)[j]=oracle(((uint32_t*)a)[j],((uint32_t*)b)[j]);
}
"""
old=(stage/'manet-z16f1-client.inc').read_text()
client+=old[old.index('static unsigned zb_key('):old.index('static bool zb_partial(')]
client+=r"""
#include "manet-z23-client.inc"
static uint32_t top[840*1792],bottom[840*1792],out[840*1792],expect[840*1792];
static void fill(unsigned w,unsigned h){
    for(unsigned i=0;i<h*840;i++){
        unsigned a=i%254+1;
        top[i]=a<<24|(a/2)*0x010101;
        bottom[i]=0xff000000u|(i*7%0xffffffu);
        out[i]=0x6b6b6b6b;
        expect[i]=i%840<w?oracle(top[i],bottom[i]):out[i];
    }
}
void drive(void){
    c23_init();
    zb_buf a={top,1792,828,3360},b={bottom,1792,828,3360},o={out,1792,828,3360};
    fill(828,1792);
    assert(!c23_vimage(&a,&b,&o,0) && !memcmp(out,expect,sizeof(out)));
    assert(c23_groups[0].direct==828*1792 && c23_groups[0].full==1);
    a.height=b.height=o.height=807;a.width=b.width=o.width=373;
    fill(373,807);
    assert(!c23_vimage(&a,&b,&b,16));
    for(unsigned y=0;y<807;y++)assert(!memcmp(bottom+y*840,expect+y*840,4*373));
    o.data=top+1;assert(c23_vimage(&a,&b,&o,16)==-9);
    o.data=out;assert(c23_vimage(&a,&b,&o,4)==-9);
    b.rowBytes=100;assert(c23_vimage(&a,&b,&o,16)==-9);b.rowBytes=3360;
    zc_group=2;fill(373,807);mutate=top+804*840;
    assert(c23_vimage(&a,&b,&o,0)==-9);mutate=NULL;
    for(unsigned j=0;j<807*840;j++)assert(out[j]==0x6b6b6b6b);
    unsigned key=zb_key(top,bottom);
    for(unsigned j=0;j<128;j++)
        assert(!c23_span(top,bottom,out,key,4*j));
    assert(pending && !c23_collect());
    assert(!c23_image(&a,&b,&o,0));
    pending(NULL);pending=NULL;assert(c23_collect());
    assert(c23_span(top,bottom,out,key,1));
    assert(!memcmp(out,expect,1024));
    assert(c23_span(top,bottom,out,key,2));
    top[61]^=1;assert(!c23_span(top,bottom,out,key,3));top[61]^=1;
    bottom[203]^=1;assert(!c23_span(top,bottom,out,key,3));bottom[203]^=1;
    assert(c23_groups[1].first==256 && c23_groups[1].reuse==256);
    fault=1;assert(!c23_image(&a,&b,&o,0) && c23_failed==1);
    fault=2;assert(!c23_image(&a,&b,&o,0) && c23_bad==1);
    fault=0;assert(!c23_image(&a,&b,&o,0));
    assert(!c23_span(top,bottom,out,key,1));
    assert(c23_sent==6);
    c23_dump();free(c23_src);free(c23_cache);
    puts("PASS staged image pair to kernel and decoded A2D, in-place, guards, stale, packed row separation, error containment");
}
"""
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    (work/'a.c').write_text(client)
    (work/'b.c').write_text(kernel)
    subprocess.run(['gcc','-std=c11','-D_XOPEN_SOURCE=700','-pthread','-I',stage,'-no-pie','-O2',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all','a.c','b.c','-o','test'],cwd=work,check=True)
    subprocess.run([work/'test'],check=True,timeout=90)
