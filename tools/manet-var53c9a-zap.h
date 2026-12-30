/* Authentication uses the unmodified, pinned ODM image and the kernel SCM API.
 * No alternative path if the platform refuses PAS13. */
#include "manet-c9a-image.h"
static bool c9a_owned;
static bool c9a_call(unsigned cmd,unsigned args,uint64_t x,uint64_t y)
{
    hakios_say("manet-gpu: c9a request=%u\n",cmd);
#ifdef B53_HOST
    return c9a_mock_call(cmd,args,x,y);
#else
    uint64_t reply=~0ULL;
    int status=hakios_scm_call(SCM_64|SCM_SIP|SCM_CALL(2,cmd),args,13,x,y,&reply);
    hakios_say("manet-gpu: c9a cmd=%u status=%d reply=%#llx\n",cmd,status,(unsigned long long)reply);
    if(status==SCM_GAVE_UP || status==2)panic("manet-gpu: incomplete PAS13 operation, retain resources");
    return !status && !reply;
#endif
}
static bool c9a_auth(struct b5f_state *a)
{
    if(c9a_owned || !c53_ready(a))return false;
    _Static_assert(sizeof(c9a_meta)==4044 && sizeof(c9a_image)==1072,"manet ODM spans");
#ifdef B53_HOST
    uint64_t pa=0x86000000;
#else
    vm_offset_t meta=0;
    if(kmem_alloc(kernel_map,&meta,16384,KMA_KOBJECT|KMA_ZERO|KMA_DATA,VM_KERN_MEMORY_IOKIT)!=KERN_SUCCESS)return false;
    /* One pinned 16K allocation retained through terminal reboot, including errors. */
    uint64_t pa=kvtophys(meta);
    if(!pa || pa>>36 || (pa&16383) || kvtophys(meta+16383)!=pa+16383)return false;
    memcpy((void *)meta,c9a_meta,sizeof(c9a_meta));
    FlushPoC_DcacheRegion(meta,16384);
    b53_fence(NULL);
#endif
    if(!c9a_call(1,0x82,pa,0))return false;
    c9a_owned=true;
    if(!c53_ready(a) || !c9a_call(2,3,0x9b09a000,4096))return false;
#ifdef B53_HOST
    volatile uint8_t *dst=c9a_mock_page;
#else
    vm_offset_t map=ml_io_map_unmappable(0x9b098000,16384,VM_WIMG_WCOMB);
    if(!map)return false;
    volatile uint8_t *dst=(volatile uint8_t *)(map+8192);
#endif
    for(unsigned i=0;i<sizeof(c9a_image);i++)dst[i]=c9a_image[i];
    b53_fence(NULL);
    bool valid=true;
    for(unsigned i=0;i<sizeof(c9a_image);i++)if(dst[i]!=c9a_image[i])valid=false;
#ifndef B53_HOST
    ml_io_unmap(map,16384);
#endif
    hakios_say("manet-gpu: c9a payload=%u\n",(unsigned)valid);
    return valid && c53_ready(a) && c9a_call(5,1,0,0);
}
static bool c9a_compare(struct b5f_state *a,uint32_t *ring,volatile uint32_t *s)
{
    volatile uint32_t *gx=x5_gx;
    if(!c53_ready(a) || gx[0x806]!=2889 || gx[0x807]!=2889 || c53_result[192] ||
       (gx[0x210]&0x80000000u) || gx[0x201] || !c9a_auth(a))return false;
    /* Normal signed ZAP transition. A separate DMA proof precedes graphics. */
    ring[2889]=c53_pkt(0x66,1);ring[2890]=0;
    if(!c1_submit(a,2891,29))return false;
    ring[2896]=c53_pkt(0x3d,3);ring[2897]=0x61048300;ring[2898]=0;ring[2899]=0x75090001;
    if(!c1_submit(a,2900,30) || c53_result[192]!=0x75090001)return false;
    hakios_say("manet-gpu: c9a dma=%#x\n",c53_result[192]);
    unsigned pos=2905,verified=0;
    for(unsigned k=0;k<3;k++){
        uint32_t *p=ring+pos;
        c6_direct(p,k==2?0x54:0x26,k==2?0xaf:0x91);
        if(!k){p[47]=c53_pkt(0x10,1);p[48]=0;}
        if(!c53_ready(a) || gx[0x3cc0]!=15 || gx[0x3cc2]!=0x17164e4f)return false;
        unsigned wb=gx[0x3cc4],rb=gx[0x3cc5];
        if(!c1_submit(a,pos+59,31+k) || !c53_ready(a))return false;
        pos+=64;
        unsigned scan=c4_scan(s,30+k,k==2?0xff54af54:0xff269126);
        hakios_say("manet-gpu: c9a step=%u wb=%u rb=%u scan=%u irq=%#x\n",
            k,gx[0x3cc4]-wb,gx[0x3cc5]-rb,scan,gx[0x201]);
        if(!scan || gx[0x201])return false;
        if(k && scan==2)verified++;
        if(!k && scan==2)return false;
    }
    return verified==2;
}
static void c9a_finish(struct b5f_state *a)
{
    if(!c9a_owned)return;
    if(x5_access(a) && x5_gx[0x806]==x5_gx[0x807] && !(x5_gx[0x210]&0x80000000u) &&
       c9a_call(6,1,0,0)){c9a_owned=false;return;}
#ifndef B53_HOST
    panic("manet-gpu: PAS13 shutdown not confirmed, retain resources");
#endif
}
