/* Exercise the same blit builder and ring logic with a software center sampler. */
#include <assert.h>
#include <stdio.h>
#include <stdbool.h>
#include <string.h>
#include "manet-var53c37z2-row.h"
#define Z2_TEST 1
struct b5f_state {unsigned head,seq,points,merged,fail;};
unsigned manet_z2_state;
struct z2_row manet_z2_row;
static uint32_t ring[8192],src[49152],dst[4352];
#define hakios_say(...) ((void)printf(__VA_ARGS__))
static void c30_sync(volatile uint32_t *p,unsigned n){
    assert((p==src && n==49152) || (p==dst && n==4352));
}
static uint64_t c22_now(void){static unsigned tick; return ++tick;}
static uint32_t c53_pkt(unsigned id,unsigned n){return id<<16|n;}
static void c29_cmd(uint32_t *p){memset(p,0,70*4);p[13]=0x1234;}
static bool c33_kick(struct b5f_state *a,uint32_t *r,unsigned from,unsigned end,unsigned fence){
    assert(r==ring && from==a->head && from<8190 && end<=8187);
    a->seq=fence;a->head=end+5;
    if(from>end){
        assert(r[from]==c53_pkt(0x10,8191-from) && end==377 && r[0]==c53_pkt(0x10,376));
        return true;
    }
    bool merged=fence>=0x3e00;
    if(merged && a->fail==1)return false;
    unsigned next=merged?0:a->points;
    for(unsigned k=from;k<end;k+=72){
        const uint32_t *p=r+k;
        unsigned w=p[44]&32767;
        assert(p[54]==next && p[56]<256 && p[56]>=next && p[14]==0);
        assert(p[31]==0x610d4000 && p[34]==16 && w>=230 && w<=238 && p[44]>>15==Z2_H);
        assert(p[45]==0x610a0000 && p[47]==8192 && p[70]==0x1234 && p[71]==0);
        assert(p[49]<=p[50] && p[51]==p[52] && p[50]<=(w-1)*256 && p[51]<=175*256);
        unsigned n=p[56]-p[54]+1;
        for(unsigned j=0;j<n;j++,next++){
            double u=p[49]-128.0+(j+0.5)*(p[50]-p[49]+256.0)/n;
            assert(u>=-0.5 && u<=((w-1)*256+0.5));
            unsigned tx=(unsigned)(u+0.5),ty=p[51],x=tx>>8,y=ty>>8;
            unsigned dx=x+1<w,dy=y+1<Z2_H?256:0;
            assert(ty==(manet_z2_row.uv[next]>>16));
            unsigned fx=tx&255,fy=ty&255;
            uint32_t *v=src+y*256+x;
            unsigned m=z2_mix(*v&255,v[dy]&255,fy),b=z2_mix(v[dx]&255,v[dx+dy]&255,fy);
            unsigned sample=z2_mix(m,b,fx);
            if(!merged)assert(sample==(manet_z2_row.native[next]&255));
            if(!merged || a->fail!=2 || next!=9)dst[next]=sample*0x01010101u;
        }
    }
    if(merged){
        assert(next==256);a->merged++;
        if(a->fail==3)dst[256]=0;
        if(a->fail==4)src[49151]=0;
        if(a->fail==6)dst[0]^=0x80;
    }else a->points=next;
    return true;
}
static bool c33_wait(struct b5f_state *a,unsigned h,unsigned f){
    assert(h==a->head && f==a->seq);
    return !(a->fail==5 && f>=0x3e00);
}
#include "manet-var53c37z3-shadow.h"
int main(void){
    struct z2_row *r=&manet_z2_row;
    for(unsigned y=0;y<176;y++)for(unsigned x=0;x<230;x++)
        r->mask[y*230+x]=(x+y*2)%217;
    struct z3_plan plan;
    for(unsigned test=0;test<4;test++){
        for(int i=0;i<256;i++){
            int x=24119+(21352*i+127)/255;
            if(test==1)x=(i-40)*96;
            if(test==2)x=34000+i*112;
            if(test==3)x=(i-10)*252;
            x=x<0?0:x>229*256?229*256:x;
            r->uv[i]=(19449u<<16)|(unsigned)x;
            r->native[i]=z2_model(r->mask,r->uv[i]);
        }
        assert(z3_make(r,&plan) && plan.count<=3 && plan.error<=1000);
        if(!test)assert(plan.count==1);
        unsigned heads[]={382,3574,3575,7900,7976,8189};
        for(unsigned fail=0;fail<=6;fail++)for(unsigned j=0;j<6;j++){
            unsigned head=heads[j];
            struct b5f_state a={head,0,0,0,fail};
            manet_z2_state=1;
            bool ok=z2_run(&a,ring,&head,src,dst);
            assert(ok==(!fail || fail==6));
            assert(manet_z2_state==(fail?4:3));
            if(ok)assert(a.points==256 && a.merged==7 && a.head==head);
        }
    }
    for(unsigned i=0;i<256;i++)r->uv[i]=(i<<7)|((i%2)<<16);
    assert(!z3_make(r,&plan));
    r->uv[0]=0xffffffff;
    assert(!z3_make(r,&plan));
    puts("z3: 168 packet/fault scenarios, nonlinear and invalid UV passed");
}
