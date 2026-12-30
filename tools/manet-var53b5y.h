/* Private 39-bit GPU address space. No SID0/CB0 publication in y. */
#include "manet-gx-images.h"
#define Y5_BYTES 0x24000u
static vm_offset_t y5_base;
#ifdef B53_HOST
static _Alignas(16384) uint8_t y5_mock[Y5_BYTES];
#endif
static bool y5_reserve(void)
{
#ifdef B53_HOST
    y5_base=(vm_offset_t)y5_mock;
    memset(y5_mock,0,sizeof(y5_mock));
#else
    if(kmem_alloc(kernel_map,&y5_base,Y5_BYTES,KMA_KOBJECT|KMA_ZERO|KMA_DATA,
       VM_KERN_MEMORY_IOKIT)!=KERN_SUCCESS)return false;
#endif
    /* Tables 0..3, SQE 4..24, AQE 25..33, scratch 34, guard 35. */
    memcpy((void *)(y5_base+0x4000),y5_sqe,sizeof(y5_sqe));
    memcpy((void *)(y5_base+0x19000),y5_aqe,sizeof(y5_aqe));
    return true;
}
static uint64_t y5_pa(unsigned page)
{
    /* Logical pages 36..53 refer to u's existing GMU allocations. */
#ifdef B53_HOST
    return 0x80000000ULL+page*4096;
#else
    vm_offset_t addr=page<36?y5_base+page*4096:u5_mem[0]+(page-36)*4096;
    uint64_t pa=kvtophys(addr);
    if(!pa || pa>>36 || (pa&4095) || pa!=kvtophys(addr&~(vm_offset_t)16383)+(addr&16383))return 0;
    if(page>=36){
        const uint64_t *l3=(const uint64_t *)manet_pool.mem[13];
        if(l3[64+page-36]!=(pa|0xe03ULL|(3ULL<<53)))return 0;
    }
    return pa;
#endif
}
static bool y5_check(void)
{
    const uint64_t *p=(const uint64_t *)y5_base;
    if(!p || memcmp((void *)(y5_base+0x4000),y5_sqe,sizeof(y5_sqe)) ||
       memcmp((void *)(y5_base+0x19000),y5_aqe,sizeof(y5_aqe)))return false;
    /* Independently check every descriptor, including the GMU-only hole. */
    for(unsigned i=0;i<2048;i++){
        uint64_t want=0;
        if(i==1)want=y5_pa(1)|3;
        if(i==512+256)want=y5_pa(2)|3;
        if(i==512+264)want=y5_pa(3)|3;
        if(i==1024+64)want=y5_pa(36)|0xe03;
        if(i==1024+65)want=y5_pa(37)|0xec3;
        if(i>=1024+74 && i<1024+82)want=y5_pa(i-1024-28)|0xe83;
        if(i>=1536 && i<1536+21)want=y5_pa(i-1536+4)|0xe87;
        if(i>=1536+32 && i<1536+41)want=y5_pa(i-1536-7)|0xe87;
        if(i==1536+48)want=y5_pa(34)|0xe03;
        if(p[i]!=want || (want && !(want>>12)))return false;
    }
    return true;
}
static bool y5_build(void)
{
    if(!y5_base || u5_count!=4)return false;
    uint64_t *p=(uint64_t *)y5_base;
    for(unsigned i=0;i<2048;i++)if(p[i])return false;
    for(unsigned i=0;i<54;i++){
        uint64_t pa=y5_pa(i);
        if(!pa)return false;
        for(unsigned j=0;j<i;j++)if(y5_pa(j)==pa)return false;
    }
    p[1]=y5_pa(1)|3;
    p[512+256]=y5_pa(2)|3;p[512+264]=y5_pa(3)|3;
    unsigned va=U5_FIRST;
    for(unsigned i=0;i<4;i++){
        const uint32_t *d=u5_blocks[i].desc;
        unsigned flags=d[2],size=d[7];
        if(flags!=u5_blocks[i].req[2] || size!=u5_blocks[i].req[7] ||
           !size || (size&4095) || size>0x60052000-va || d[1] || d[6]!=va ||
           d[0]!=((flags&1)?va:0))return false;
        if(flags&1)for(unsigned j=0;j<size;j+=4096){
            unsigned index=(va+j-U5_FIRST)/4096;
            p[1024+64+index]=y5_pa(36+index)|0xe03u|((flags&2)?0:64)|((flags&4)?0:128);
        }
        va+=size;
    }
    if(va!=0x60052000)return false;
    for(unsigned i=0;i<(sizeof(y5_sqe)+4095)/4096;i++)p[1536+i]=y5_pa(4+i)|0xe87;
    for(unsigned i=0;i<(sizeof(y5_aqe)+4095)/4096;i++)p[1536+32+i]=y5_pa(25+i)|0xe87;
    p[1536+48]=y5_pa(34)|0xe03;
#ifndef B53_HOST
    FlushPoC_DcacheRegion(y5_base+0x4000,Y5_BYTES-0x4000);
    for(unsigned i=4;i;i--)FlushPoC_DcacheRegion(y5_base+(i-1)*4096,4096);
    b53_fence(NULL);
#endif
    return y5_check();
}
static bool y5_ready(struct b5f_state *a)
{
    if(!v5_layout(a))return false;
    /* CB0 and CB2 share the pre-existing 16 KiB bank aperture. */
    volatile const uint32_t *c=a->cb-0x2000/4;
    unsigned ctl=c[0],fsr=c[0x58/4];
    bool good=!ctl && !(fsr&~0x400u) && y5_build() && v5_layout(a);
    hakios_say("manet-gpu: b5y private=%u cb0=%#x fsr=%#x sid0_blocked=1 published=0\n",
        (unsigned)good,ctl,fsr);
    if(good)hakios_say("manet-gpu: b5y leaves=41 shared=10 sqe=%u aqe=%u scratch=1 plan=0x61000000,0x61020000\n",
        (unsigned)sizeof(y5_sqe),(unsigned)sizeof(y5_aqe));
    return good;
}
