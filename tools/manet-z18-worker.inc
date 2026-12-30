/* Single transfer after the two NativeMetal draws. The service thread remains
 * the only owner of the GPU. The client retains the mappings until detach. */
static unsigned z18_state,z18_result;
static vm_offset_t z18_tab,z18_ptr[2];
unsigned manet_z18_copy(uintptr_t,uintptr_t,uintptr_t);
unsigned manet_z18_copy(uintptr_t table,uintptr_t src,uintptr_t dst)
{
    if(!table || !src || !dst || ((src|dst|table)&16383) || src==dst)return 0;
    unsigned ready=1;
    if(!__atomic_compare_exchange_n(&z18_state,&ready,2,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return 0;
    z18_tab=table;z18_ptr[0]=src;z18_ptr[1]=dst;
    __atomic_store_n(&z18_state,3,__ATOMIC_RELEASE);
    for(unsigned i=0;i<4000;i++){
        if(__atomic_load_n(&z18_state,__ATOMIC_ACQUIRE)==4)return z18_result;
        z11_pause();
    }
    panic("manet-z18: completion timeout, retain mappings");
    return 0;
}
static void z18_sync(void)
{
    for(unsigned b=0;b<2;b++)for(unsigned i=0;i<Z18_STORAGE;i+=64)
        __asm__ volatile("dc civac, %0"::"r"(z18_ptr[b]+i):"memory");
    b53_fence(NULL);
}
static bool z18_content(bool copied)
{
    const volatile uint32_t *src=(const volatile uint32_t *)z18_ptr[0];
    const volatile uint32_t *dst=(const volatile uint32_t *)z18_ptr[1];
    unsigned bad=0,guard=0;
    for(unsigned i=0;i<Z18_STORAGE/4;i++){
        const unsigned j=i-Z18_GUARD/4;
        if(j<Z18_PAYLOAD/4){
            uint32_t px=z18_pixel(j);
            bad+=src[i]!=px || dst[i]!=(copied?px:~px);
        }else guard+=src[i]!=z18_sentinel(i,0) || dst[i]!=z18_sentinel(i,1);
    }
    hakios_say("manet-z18: copied=%u pixels=%u bad=%u guard=%u\n",(unsigned)copied,Z18_PAYLOAD/4,bad,guard);
    return !bad && !guard;
}
static unsigned z18_execute(void)
{
    if(c19.done!=6 || c16_warm!=5 || c19.busy || c19.failed || !c19_idle() ||
       !c19.device.drained || !c19.device.removed || z11_branch || z11_fence)return 0;
    uint64_t *root=(uint64_t *)y5_base,*tables=(uint64_t *)z18_tab;
    if(root[4] || !z18_content(false))return 0;
    // The table and two IOBufferMemoryDescriptors are distinct, pinned kernel
    // allocations. Translate each page separately, including the leaf tables.
    memset(tables,0,Z18_TABLE_BYTES);
    uint64_t l2=kvtophys(z18_tab);
    if(!l2 || (l2&16383) || l2>>36)return 0;
    for(unsigned b=0;b<2;b++){
        for(unsigned j=0;j<Z18_PAYLOAD/4096;j++){
            unsigned page=b*(Z18_MAX/4096)+Z18_GUARD/4096+j;
            unsigned block=page/512;
            if(block>=8)return 0;
            vm_offset_t ptr=z18_ptr[b]+Z18_GUARD+4096*j;
            uint64_t pa=kvtophys(ptr);
            uint64_t leaf=kvtophys(z18_tab+4096*(block+1));
            if(!pa || !leaf || ((pa|leaf)&4095) || (pa|leaf)>>36 ||
               kvtophys(ptr+4095)!=pa+4095)return 0;
            if(tables[block] && tables[block]!=(leaf|3))return 0;
            tables[block]=leaf|3;
            tables[512+page]=pa|(b?0xe43ULL:0xec3ULL)|(3ULL<<53);
        }
    }
    z18_sync();
    FlushPoC_DcacheRegion(z18_tab,Z18_TABLE_BYTES);
    b53_fence(NULL);
    z11_branch=l2|3;
    root[4]=z11_branch;
    FlushPoC_DcacheRegion(y5_base,4096);
    b53_fence(NULL);
    bool ok=c19_submit(7,0xff317091u);
    if(!ok || !c19_idle() || !c19.device.drained || !c19.device.removed ||
       c19.done!=7 || c19.busy || c19.failed || root[4]!=z11_branch)
        panic("manet-z18: detach not confirmed, retain mappings");
    root[4]=0;
    FlushPoC_DcacheRegion(y5_base,4096);
    b53_fence(NULL);
    z11_branch=0;
    if(!y5_check() || root[4])panic("manet-z18: root integrity failure");
    z18_sync();
    unsigned fence=z11_fence;
    z11_fence=0;
    bool match=z18_content(true);
    unsigned irq=__atomic_load_n(&c19.device.w->latched,__ATOMIC_ACQUIRE);
    hakios_say("manet-z18: ticket=%u fence=%u reset=%u drain=%u removed=%u branch=0 irq=%u\n",
        c19.done,fence,c19.device.reset,c19.device.drained,c19.device.removed,irq);
    return match && fence==7 && !irq?fence:0;
}
static void z18_worker(void)
{
    if(!z11_result || z11_result!=6)return;
    __atomic_store_n(&z18_state,1,__ATOMIC_RELEASE);
    for(unsigned i=0;i<12000 && __atomic_load_n(&z18_state,__ATOMIC_ACQUIRE)==1;i++)z11_pause();
    unsigned ready=1;
    if(__atomic_compare_exchange_n(&z18_state,&ready,5,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return;
    while(__atomic_load_n(&z18_state,__ATOMIC_ACQUIRE)==2)z11_pause();
    if(__atomic_load_n(&z18_state,__ATOMIC_ACQUIRE)!=3)return;
    z18_result=z18_execute();
    z18_tab=z18_ptr[0]=z18_ptr[1]=0;
    __atomic_store_n(&z18_state,4,__ATOMIC_RELEASE);
}
