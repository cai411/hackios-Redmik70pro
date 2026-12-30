/* Host-only validation of actual packet construction, not a hardware test. */
#include <assert.h>
#include <stdio.h>
#include <stdbool.h>
#include <string.h>
#include "manet-var53c37z2-row.h"
#define Z2_TEST 1
struct b5f_state { unsigned index,wraps,fail; };
unsigned manet_z2_state;
struct z2_row manet_z2_row;
static uint32_t ring[8192], src[49152], dst[4352];
static unsigned last,seq;
#define hakios_say(...) ((void)printf(__VA_ARGS__))
static void c30_sync(volatile uint32_t *p,unsigned n){
    assert((p==src && n==49152) || (p==dst && n==4352));
}
static uint64_t c22_now(void){return 1;}
static uint32_t c53_pkt(unsigned id,unsigned count){return id<<16|count;}
static void c29_cmd(uint32_t *p){memset(p,0,70*4);p[13]=0x1234;}
static bool c33_kick(struct b5f_state *a,uint32_t *r,unsigned from,unsigned end,unsigned fence){
    assert(r==ring && from==last && from<8190 && end<=8187);
    if(a->fail==1)return false;
    if(from>end){
        assert(r[from]==c53_pkt(0x10,8191-from) && end==377 && r[0]==c53_pkt(0x10,376));
        a->wraps++;
    }else{
        assert(end-from==72*64);
        for(unsigned k=from;k<end;k+=72){
            const uint32_t *p=r+k;
            unsigned i=a->index++;
            assert(i<Z2_N && p[54]==i && p[56]==i && p[14]==0);
            assert(p[31]==0x610d4000 && p[34]==16 && p[44]==(Z2_W|(Z2_H<<15)));
            assert(p[45]==0x610a0000 && p[47]==8192 && p[70]==0x1234 && p[71]==0);
            assert(p[49]==p[50] && p[51]==p[52] && p[49]<65536 && p[51]<65536);
            unsigned uv=p[49]|(p[51]<<16);
            assert(uv==manet_z2_row.uv[i] && z2_valid(uv));
            if(a->fail!=2 || i!=7)dst[i]=z2_model(manet_z2_row.mask,uv);
        }
        if(a->fail==3)dst[256]=0;
        if(a->fail==4)src[49151]=0;
    }
    seq=fence;last=end+5;
    return true;
}
static bool c33_wait(struct b5f_state *a,unsigned h,unsigned f){
    assert(h==last && f==seq);
    return a->fail!=5;
}
#include "manet-var53c37z2-shadow.h"
int main(void){
    struct z2_row *r=&manet_z2_row;
    for(unsigned i=0;i<sizeof(r->mask);i++)r->mask[i]=(uint8_t)i;
    for(unsigned i=0;i<256;i++){
        r->uv[i]=(i*229u*256u/255u)|((i*175u*256u/255u)<<16);
        r->native[i]=z2_model(r->mask,r->uv[i]);
    }
    assert(!z2_valid(229*256+1) && !z2_valid((175*256+1)<<16));
    assert(z2_mix(255,0,128)==128 && z2_mix(0,255,128)==128);
    unsigned heads[]={382,3574,3575,7900,7976,8189};
    for(unsigned fail=0;fail<=5;fail++)for(unsigned j=0;j<6;j++){
        struct b5f_state a={0,0,fail};
        manet_z2_state=1;
        unsigned h=last=heads[j];
        bool ok=z2_run(&a,ring,&h,src,dst);
        assert(ok==(fail==0 || fail==2));
        assert(manet_z2_state==(fail?4:3));
        if(ok)assert(a.index==256 && a.wraps>=3 && h==last);
    }
    struct b5f_state a={0};
    unsigned h=last=382;
    manet_z2_state=1;
    r->uv[0]=0xffffffff;
    assert(!z2_run(&a,ring,&h,src,dst) && !a.index);
    puts("z2: 36 ring/fault cases and invalid UV passed");
}
