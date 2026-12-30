/* A dedicated, permanently pinned, zero-descriptor page. Never use the
 * private firmware tree here. This is a disabled TTBR0 probe only. */
#ifndef B53_HOST
static vm_offset_t b5e_page;
static bool b5e_alloc(void)
{
    return !b5e_page && PAGE_SIZE==16384 &&
        kmem_alloc(kernel_map,&b5e_page,16384,KMA_KOBJECT|KMA_ZERO|KMA_DATA,
                   VM_KERN_MEMORY_IOKIT)==KERN_SUCCESS;
}
#define b5e_pa() kvtophys(b5e_page)
#define b5e_flush() FlushPoC_DcacheRegion(b5e_page,16384)
#endif
static bool b5e_empty(void)
{
    volatile const uint64_t *v=(volatile const uint64_t *)b5e_page;
    for(unsigned i=0;i<2048;i++) if(v[i]) return false;
    return true;
}
static __attribute__((noinline)) void b5e_write(volatile uint64_t *ptr,uint64_t value)
{
#ifdef B53_HOST
    b5e_mock(ptr,value);
#else
    *ptr=value;
    __asm__ volatile("dsb sy" ::: "memory");
#endif
}
static bool b5e_hold(void)
{
    hakios_say("manet-gpu: b5e hold=1 pinned=1 revoke_unverified=1\n");
#ifdef B53_HOST
    b5e_held=true;
    return false;
#else
    panic("manet-gpu: b5e uncertain disabled TTBR0, retain mappings and clocks");
#endif
}
static bool b5e_trial(struct b53_ro *p,struct b3_watch *w,struct b5_view *view)
{
    if(!b5d_safe(p,w,view) || view->v[0]!=1 || view->v[1]!=0x1f300 ||
       view->v[3]!=0x80803520 || (view->v[2]&~0x60ULL)!=0x38011 ||
       !b5e_alloc() || !b5e_page || (b5e_page&16383))return false;
    uint64_t pa=b5e_pa();
    if(!pa || pa>>36 || (pa&16383) || !b5e_empty())return false;
    for(unsigned i=4;i<=5;i++)if((view->v[i]&0x0000ffffffffc000ULL)==pa)return false;
    for(unsigned i=0;i<17;i++)
        for(unsigned j=0;j<manet_units[i];j+=4)
            if(kvtophys(manet_pool.mem[i]+4096*j)==pa)return false;
    b5e_flush();
    b53_fence(NULL);
    volatile uint64_t *reg=(volatile uint64_t *)(p->cb+8);
    hakios_say("manet-gpu: b5e begin empty=1 pinned=1 reset=1 translation=0\n");
    if(!b5e_empty() || b5e_pa()!=pa || !b5d_safe(p,w,view))return false;
    b5e_write(reg,pa);
    view->v[4]=pa;
    if(!b5d_safe(p,w,view) || !b5e_empty() || b5e_pa()!=pa)return b5e_hold();
    hakios_say("manet-gpu: b5e installed=1 leaves=0 blocked=1\n");
    if(!b5d_safe(p,w,view))return b5e_hold();
    b5e_write(reg,0);
    view->v[4]=0;
    if(!b5d_safe(p,w,view) || !b5e_empty() || b5e_pa()!=pa ||
       !b5d_safe(p,w,view))return b5e_hold();
    hakios_say("manet-gpu: b5e cleared=1 ttbr1_unchanged=1 pinned=1 tlbi=0 translation=0\n");
    return true;
}
