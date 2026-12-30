#include "manet-a750-fill.h"
static bool c1_submit(struct b5f_state *a,unsigned pos,unsigned fence)
{
    uint32_t *ring=(uint32_t *)(y5_base+36*4096);
    volatile uint32_t *gx=x5_gx,*ptr=c53_result;
    if(!c53_ready(a) || pos>8192-5 || ptr[1]!=fence-1)return false;
    ring[pos++]=c53_pkt(0x46,4);
    ring[pos++]=0x08000031;ring[pos++]=0x61048004;ring[pos++]=0;ring[pos++]=fence;
#ifndef B53_HOST
    FlushPoC_DcacheRegion((vm_offset_t)ring,32768);
#endif
    b53_fence(NULL);
    if(!c53_ready(a))return false;
    if(fence==1)c53_put(gx+0x808,1);
    c53_put(gx+0x807,pos);
#ifdef B53_HOST
    c1_emulate(gx,ptr,ring,pos,fence);
#endif
    bool done=false;
    for(unsigned i=0;i<2000 && c53_ready(a);i++){
        b53_fence(NULL);
        if(ptr[1]==fence && gx[0x806]==pos){done=true;break;}
        f5_wait();
    }
    if(!x5_access(a))return false;
    unsigned fault=gx[GEN7_CP_HW_FAULT],intr=gx[GEN7_CP_INTERRUPT_STATUS],prot=gx[GEN7_CP_PROTECT_STATUS];
    hakios_say("manet-gpu: c1 fence=%u actual=%u r=%u w=%u shadow=%u fault=%#x intr=%#x prot=%#x fsr=%#x\n",
        fence,ptr[1],gx[0x806],gx[0x807],ptr[0],fault,intr,prot,(a->cb-0x2000/4)[0x58/4]);
    return done && !fault && !intr && !prot && gx[0x807]==pos && c53_ready(a);
}
static void c53_run(struct b5f_state *a)
{
    volatile uint32_t *gx=x5_gx,*scratch=c53_result+1024;
    uint32_t *ring=(uint32_t *)(y5_base+36*4096);
    bool setup=c53_setup(a);
    hakios_say("manet-gpu: c1 setup=%u\n",(unsigned)setup);
    if(!setup || gx[0x806] || gx[0x807] || c53_result[1])return;
    for(unsigned i=0;i<1024;i++)if(scratch[i])return;
    const unsigned fields[][2]={{0x800,0x61040000},{0x801,0},{0x802,0x20c},
        {0x804,0x61048000},{0x805,0},{0xa98,0x61048008},{0xa99,0}};
    for(unsigned i=0;i<7;i++){
        if(!c53_ready(a))return;
        volatile uint32_t *r=gx+fields[i][0];
        c53_put(r,fields[i][1]);
        if(*r!=fields[i][1]){
            hakios_say("manet-gpu: c1 mismatch reg=%#x value=%#x\n",fields[i][0],*r);
            return;
        }
    }
    uint32_t init[]={c53_pkt(0x17,1),1u<<27,c53_pkt(0x48,7),0x94b,3,0x20000000,2,0x61030000,0,1u<<31};
    memcpy(ring,init,sizeof(init));
    bool first=c1_submit(a,10,1),dma=false,fill=false;
    if(first){
        ring[15]=c53_pkt(0x3d,3);ring[16]=0x61049000;ring[17]=0;ring[18]=0xa7500001;
        dma=c1_submit(a,19,2) && scratch[0]==0xa7500001;
        for(unsigned i=1;i<1024;i++)if(scratch[i])dma=false;
        hakios_say("manet-gpu: c1 dma=%u value=%#x\n",(unsigned)dma,scratch[0]);
    }
    if(dma){
        /* Linear 64 x 8 pixels at scratch + 1024. Preserve the DMA marker. */
        memcpy(ring+24,c53_fill_words,sizeof(c53_fill_words));
        bool finished=c1_submit(a,24+sizeof(c53_fill_words)/4,3);
        b53_fence(NULL);
        unsigned pixels=0,extra=0;
        for(unsigned i=0;i<1024;i++){
            if(i>=256 && i<768)pixels+=scratch[i]==0xff398039u;
            else extra+=scratch[i]!=(i?0:0xa7500001u);
        }
        fill=finished && pixels==512 && !extra;
        hakios_say("manet-gpu: c1 fill=%u pixels=%u extra=%u first=%#x last=%#x\n",
            (unsigned)fill,pixels,extra,scratch[256],scratch[767]);
    }
    if(x5_access(a)){
        c53_put(gx+0x808,3);
        hakios_say("manet-gpu: c1 halt=%#x init=%u dma=%u fill=%u\n",gx[0x808],(unsigned)first,(unsigned)dma,(unsigned)fill);
    }
}
