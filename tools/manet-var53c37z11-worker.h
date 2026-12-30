/* The fourth ticket is already drained. The only consumer is c20_worker. */
static unsigned z11_state,z11_result;
static vm_offset_t z11_tab,z11_cpu[2];
static void z11_pause(void)
{
    assert_wait_timeout((event_t)&z11_state,THREAD_UNINT,5,NSEC_PER_MSEC);
    thread_block(THREAD_CONTINUE_NULL);
}
unsigned manet_z11_copy(uintptr_t,uintptr_t,uintptr_t);
unsigned manet_z11_copy(uintptr_t tab,uintptr_t src,uintptr_t dst)
{
    if(!tab || !src || !dst || ((tab|src|dst)&16383) || src==dst)return 0;
    for(unsigned i=0;i<3000 && !__atomic_load_n(&z11_state,__ATOMIC_ACQUIRE);i++)z11_pause();
    unsigned ready=1;
    if(!__atomic_compare_exchange_n(&z11_state,&ready,2,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return 0;
    z11_tab=tab;z11_cpu[0]=src;z11_cpu[1]=dst;
    __atomic_store_n(&z11_state,3,__ATOMIC_RELEASE);
    for(unsigned i=0;i<4000;i++){
        if(__atomic_load_n(&z11_state,__ATOMIC_ACQUIRE)==4)return z11_result;
        z11_pause();
    }
    // Never unwind into buffer retirement with unknown DMA ownership.
    panic("manet-z11: completion timeout, retain mappings");
    return 0;
}
static void z11_sync(void)
{
    for(unsigned i=0;i<2;i++)
        for(unsigned j=0;j<131072;j+=64)
            __asm__ volatile("dc civac, %0"::"r"(z11_cpu[i]+j):"memory");
    b53_fence(NULL);
}
static bool z11_content(bool after)
{
    volatile uint32_t *src=(volatile uint32_t *)z11_cpu[0],*dst=(volatile uint32_t *)z11_cpu[1];
    unsigned source=0,guard=0,copy=0;
    for(unsigned j=0;j<32768;j++){
        uint32_t a=0x53100000u^j,b=0x75100000u^j;
        source+=src[j]!=a;
        if(j>=4096 && j<28672)copy+=dst[j]!=(after?a:b);
        else guard+=dst[j]!=b;
    }
    hakios_say("manet-z11: after=%u src_bad=%u dst_bad=%u guard_bad=%u\n",
        (unsigned)after,source,copy,guard);
    return !source && !copy && !guard;
}
static bool z11_validate(void)
{
    uint64_t *t=(uint64_t *)z11_tab,pa=kvtophys(z11_tab);
    if(!pa || (pa&16383) || pa>>36 || kvtophys(z11_tab+16383)!=pa+16383)return false;
    for(unsigned i=0;i<2048;i++){
        uint64_t expected=0;
        if(i==4)expected=(pa+4096)|3;
        if(i==512)expected=(pa+8192)|3;
        if(i>=1024+448 && i<1536){
            unsigned slot=i>=1024+480?0:1;
            uint64_t addr=kvtophys(z11_cpu[slot]+(i%32)*4096);
            if(!addr || (addr&4095) || addr>>36 || (addr&~16383ULL)==pa)return false;
            for(unsigned j=0;j<468;j++)if(addr==y5_pa(j))return false;
            for(unsigned j=1024+448;j<i;j++)if((t[j]&0xffffff000ULL)==addr)return false;
            expected=addr|0xe03ULL|(3ULL<<53);
        }
        if(t[i]!=expected)return false;
    }
    return z11_content(false);
}
static unsigned z11_execute(void)
{
    if(c19.done!=4 || c19.busy || c19.failed || !c19_idle() || !c19.device.removed ||
       !c19.device.drained || c16_warm!=3 || !z11_validate())return 0;
    uint64_t *root=(uint64_t *)y5_base,*t=(uint64_t *)z11_tab;
    if(root[4] || z11_branch || z11_fence)return 0;
    // Guard the outer 16 KiB of each BO on both ends. EL0 RO source and RW
    // destination, XN, same normal non-cacheable attribute as the tested c14 surfaces.
    for(unsigned j=0;j<64;j++){
        uint64_t *leaf=t+1024+448+j;
        if(j%32<4 || j%32>=28)*leaf=0;
        else *leaf|=j>=32?0xc0ULL:0x40ULL;
    }
    z11_sync();
    FlushPoC_DcacheRegion(z11_tab,16384);
    b53_fence(NULL);
    z11_branch=t[4];
    root[4]=z11_branch;
    FlushPoC_DcacheRegion(y5_base,4096);
    b53_fence(NULL);
    hakios_say("manet-z11: staged=48 guards=16 detached=1\n");
    bool ok=c19_submit(5,0xff317091u);
    if(!ok || !c19_idle() || !c19.device.removed || !c19.device.drained ||
       c19.done!=5 || c19.busy || c19.failed || root[4]!=z11_branch)
        panic("manet-z11: unconfirmed detach, retain BOs");
    root[4]=0;
    FlushPoC_DcacheRegion(y5_base,4096);
    b53_fence(NULL);
    z11_branch=0;
    if(!y5_check() || root[4])panic("manet-z11: root integrity failure");
    z11_sync();
    bool match=z11_content(true);
    hakios_say("manet-z11: ticket=%u fence=%u reset=%u drain=%u removed=%u branch=0 irq=%u\n",
        c19.done,z11_fence,c19.device.reset,c19.device.drained,c19.device.removed,
        __atomic_load_n(&c19.device.w->latched,__ATOMIC_ACQUIRE));
    return match && z11_fence==5 && !c19.device.w->latched;
}
static void z11_worker(void)
{
    __atomic_store_n(&z11_state,1,__ATOMIC_RELEASE);
    for(unsigned i=0;i<6000 && __atomic_load_n(&z11_state,__ATOMIC_ACQUIRE)==1;i++)z11_pause();
    unsigned ready=1;
    if(__atomic_compare_exchange_n(&z11_state,&ready,5,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return;
    while(__atomic_load_n(&z11_state,__ATOMIC_ACQUIRE)==2)z11_pause();
    if(__atomic_load_n(&z11_state,__ATOMIC_ACQUIRE)!=3)return;
    z11_result=z11_execute();
    z11_tab=z11_cpu[0]=z11_cpu[1]=0;
    __atomic_store_n(&z11_state,4,__ATOMIC_RELEASE);
}
