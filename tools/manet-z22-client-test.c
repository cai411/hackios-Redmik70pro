/* Exercise the production CA22 consumer with delayed dispatch and a software
 * texture device. The reference uses two Q8 lerps. The fake device rounds once. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include <string.h>
#include <assert.h>
#include <sys/ioctl.h>
#include "manet-z22-abi.h"
#define ZB_GET(x) __atomic_load_n(&(x),__ATOMIC_ACQUIRE)
#define ZB_SET(x,v) __atomic_store_n(&(x),(v),__ATOMIC_RELEASE)
#define ZB_ADD(x) __atomic_fetch_add(&(x),1,__ATOMIC_RELAXED)
typedef void (*zd_sampler_fn)(const uint8_t *,unsigned,uint32_t *,unsigned);
static int zd_fd=7;
static unsigned zf_deadline,fault,seq;
static uint64_t now=1000;
static uint64_t mach_absolute_time(void){return now++;}
static uint64_t micros(uint64_t t){return t;}
static int zb_lock(unsigned *v){return !__atomic_exchange_n(v,1,__ATOMIC_ACQUIRE);}
#define dispatch_get_global_queue(...) 0
static void (*queued)(void *);
#define dispatch_async_f(q,p,f) do{assert(!queued);queued=f;}while(0)
static int fake_ioctl(int fd,unsigned long cmd,struct ca22_req *r);
#define ioctl fake_ioctl
#define say printf
#include "manet-z22-client.inc"

static uint8_t sd[128],info[64],vec[16],delta[16];
static uint32_t texture[CA22_PIXELS],out[CA22_WIDTH+2],expected[CA22_WIDTH];
static void word(void *p,unsigned val){memcpy(p,&val,4);}
static void ptr(void *p,const void *v){memcpy(p,&v,8);}
static void setup(unsigned w,unsigned h,unsigned scale){
    memset(sd,0,sizeof(sd));memset(info,0,sizeof(info));
    ptr(sd,info);ptr(sd+16,vec);ptr(sd+24,delta);ptr(info,texture);
    word(info+16,w*4);word(info+24,w);word(info+28,h);
    word(info+32,w*65536-1);word(info+36,h*65536-1);
    sd[48]=5;word(sd+52,scale/2);word(sd+56,scale);word(sd+60,scale/2);
    word(sd+92,0x3f800000);word(sd+96,0x3f800000);word(vec+12,0x3f800000);
}
static unsigned lerp(unsigned a,unsigned b,unsigned f){
    return (a*(256-f)+b*f+128)>>8;
}
static unsigned pixel(const uint32_t *t,unsigned pitch,unsigned w,unsigned h,unsigned x,unsigned y,int device){
    unsigned ix=x>>8,iy=y>>8,dx=ix+1<w,dy=iy+1<h?pitch:0,result=0;
    assert(ix<w && iy<h);
    t+=iy*pitch+ix;x&=255;y&=255;
    for(unsigned j=0;j<32;j+=8){
        unsigned a=(*t>>j)&255,b=(t[dy]>>j)&255,c=(t[dx]>>j)&255,d=(t[dx+dy]>>j)&255;
        unsigned v=device?(((a*(256-y)+b*y)*(256-x)+(c*(256-y)+d*y)*x+32768)>>16):
                    lerp(lerp(a,b,y),lerp(c,d,y),x);
        result|=v<<j;
    }
    return result;
}
static void reference(const uint8_t *p,unsigned n,uint32_t *dst,unsigned flags){
    unsigned w=z22_word(info+24),h=z22_word(info+28);
    int y=(int)(z22_word(p+60)>>8)-128;
    y=y<0?0:y>(int)(h-1)*256?(int)(h-1)*256:y;
    for(unsigned i=0;i<n;i++){
        int x=(int)((z22_word(p+52)+i*z22_word(p+56))>>8)-128;
        x=x<0?0:x>(int)(w-1)*256?(int)(w-1)*256:x;
        dst[i]=pixel(texture,w,w,h,x,y,0);
    }
}
static int fake_ioctl(int fd,unsigned long cmd,struct ca22_req *r){
    assert(fd==7 && cmd==_IOWR('H',50,struct ca22_req) && ca22_valid(r));
    if(fault==1){errno=EBUSY;return -1;}
    for(unsigned j=0;j<r->rows;j++)for(unsigned i=0;i<CA22_WIDTH;i++){
        unsigned x=z22_axis(i,CA22_WIDTH,r->x0,r->x1,r->width);
        unsigned y=z22_axis(j,r->rows,r->y0,r->y1,r->height);
        z22_dst[j*CA22_PITCH+i]=pixel(z22_src,r->pitch,r->width,r->height,x,y,1);
    }
    r->seq=++seq;r->fence=0x5300+r->seq+(fault==2);
    if(fault==3)memset(z22_dst,0,r->rows*CA22_PITCH*4);
    return 0;
}
static void complete(void){assert(queued);queued(NULL);queued=NULL;}
static int draw(unsigned row,unsigned scale){
    word(sd+60,row*scale+scale/2);
    memset(out,0x5a,sizeof(out));
    int used=z22_project(1,reference,sd,828,out+1,0);
    assert(out[0]==0x5a5a5a5a && out[829]==0x5a5a5a5a);
    if(used){
        reference(sd,828,expected,0);
        for(unsigned i=0;i<828*4;i++)
            assert(abs((int)((uint8_t *)expected)[i]-(int)((uint8_t *)(out+1))[i])<=1);
    }else for(unsigned i=1;i<=828;i++)assert(out[i]==0x5a5a5a5a);
    return used;
}
int main(void){
    unsigned s=1234;
    for(unsigned i=0;i<CA22_PIXELS;i++)texture[i]=(s=s*1664525u+1013904223u);
    z22_init();assert(z22_src && z22_dst);
    struct z22_stats *g=z22_groups+1;
    for(unsigned mul=1;mul<=4;mul*=2){
        unsigned step=65536/mul;
        setup(828/mul,1792/mul,step);
        now+=50000;
        assert(!draw(0,step) && queued);
        assert(!draw(1,step) && !z22_ok==(mul==1));complete();
        for(unsigned i=0;i<1792;i++)assert(draw(i,step));
        assert(draw(100,step));
        texture[0]^=1;assert(!draw(0,step));texture[0]^=1;
        unsigned t=828/mul*(1792/mul)-1;
        texture[t]^=1;assert(!draw(1791,step));texture[t]^=1;
        word(sd+64,1);assert(!draw(60,step));word(sd+64,0);
        word(delta+12,0x3e800000);assert(!draw(42,step));word(delta+12,0);
        word(sd+56,0xffffffff);assert(!draw(10,step));
        assert(!queued);
    }
    /* 4x clamps the last two Y positions to the same texel. The first two
     * positions are both reference trials, so only the bottom adds a hit. */
    assert(g->gpu==3521 && g->copy==1761 && g->reuse==4 && !g->bad && g->stale==6);
    setup(414,256,32768);
    for(fault=1;fault<=3;fault++){
        now+=50000;assert(!draw(0,32768));complete();
        if(fault<=2)assert(!draw(0,32768));
    }
    assert(draw(0,32768) && z22_stop && g->bad==1 && !draw(1,32768));
    assert(z22_failed==2 && z22_ok==4 && !queued);
    assert(g->audit+g->gpu+g->reuse+g->copy==g->ready);
    z22_dump();free(z22_src);
    puts("PASS delayed results, full-height 1:1/2x/4x, changed source, audit failure, busy, bad fence and shutdown");
}
