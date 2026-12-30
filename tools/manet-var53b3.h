/* Fault-only SID5 match. No translation, bank programming, ASID
 * invalidation or DMA. CM3 stays reset. No lease survives this function. */
#ifndef B53_HOST
extern kern_return_t gic_v3_spi_attach(uint32_t,bool,void (*)(void *,uint32_t),void *);
extern void gic_v3_spi_mask(uint32_t);
extern void gic_v3_spi_detach(uint32_t);
#endif
enum { B3_GLOBAL=32+0x2a1, B3_CB2=32+0x2a7, B3_MATCH=0x80000005u };
struct b3_watch { unsigned latched; };
static void b3_interrupt(void *cookie,uint32_t id)
{
    struct b3_watch *w=cookie;
    __atomic_fetch_or(&w->latched,id==B3_GLOBAL ? 1u : 2u,__ATOMIC_RELEASE);
    gic_v3_spi_mask(id);
}
static __attribute__((noinline)) uint64_t b3_root(volatile const uint64_t *ptr)
{
    return *ptr;
}
static __attribute__((noinline)) void b3_set_match(volatile uint32_t *smr,uint32_t value)
{
#ifdef B53_HOST
    b3_mock_store(smr,value);
#else
    *smr=value;
    __asm__ volatile("dsb sy" ::: "memory");
#endif
}
static bool b3_idle(volatile const uint32_t *d,unsigned id)
{
    unsigned i=id/32,bit=1u<<(id%32);
    return !((manet_stream_read(d+0x100/4+i)|manet_stream_read(d+0x200/4+i)|
        manet_stream_read(d+0x300/4+i))&bit);
}
static bool b3_ok(struct b53_ro *p,struct b3_watch *w,const uint64_t *saved,unsigned match)
{
    if(!b53_guard(p) || p->global[0]!=0x290406 || p->cb[0]!=saved[9] ||
        p->global[0x1808/4]!=saved[0] || p->global[0x1008/4]!=saved[1] ||
        b3_root((volatile const uint64_t *)(p->cb+8))!=saved[4] ||
        b3_root((volatile const uint64_t *)(p->cb+10))!=saved[5]) return false;
    for(unsigned i=0;i<24;i++)
        if(manet_stream_read(p->global+0x800/4+i)!=(i==5 ? match : 0) ||
            manet_stream_read(p->global+0xc00/4+i)!=0x20000) return false;
    return b53_guard(p) && !__atomic_load_n(&w->latched,__ATOMIC_ACQUIRE);
}
static bool b3_fault_only(struct b53_ro *p,const uint64_t *saved)
{
    struct b3_watch w={0};
    volatile uint32_t *smr=(volatile uint32_t *)(p->global+0x814/4);
    unsigned attached=0,writes=0;
    bool matched=false,restored=false;
    hakios_say("manet-gpu: b3 begin reset=1 translation=0\n");
    if(!b3_ok(p,&w,saved,0)) return false;
    hakios_say("manet-gpu: b3 roots64=1\n");
    vm_offset_t mapping=ml_io_map_unmappable(0x17100000,0x4000,VM_WIMG_IO);
    if(!mapping) return false;
    volatile const uint32_t *d=(volatile const uint32_t *)mapping;
    if(!b3_idle(d,B3_GLOBAL) || !b3_idle(d,B3_CB2)) goto out;
    if(gic_v3_spi_attach(B3_GLOBAL,false,b3_interrupt,&w)!=KERN_SUCCESS) goto out;
    attached=1;
    if(gic_v3_spi_attach(B3_CB2,false,b3_interrupt,&w)!=KERN_SUCCESS) goto out;
    attached=2;
    hakios_say("manet-gpu: b3 handlers=2 global=705 bank=711\n");
    if(!b3_ok(p,&w,saved,0)) goto out;
    /* A valid exact match is permitted only while S2CR is already FAULT. */
    if(manet_stream_read(smr) || manet_stream_read(p->global+0xc14/4)!=0x20000) goto out;
    b3_set_match(smr,B3_MATCH);
    writes++;
    matched=b3_ok(p,&w,saved,B3_MATCH);
    /* Never overwrite a foreign route. No tables were published, even if
     * the temporary FAULT match cannot be removed. */
    if(manet_stream_read(smr)==B3_MATCH &&
        manet_stream_read(p->global+0xc14/4)==0x20000 &&
        p->gmu[0x16000/4]==1 && !(p->cb[0]&1)){
        b3_set_match(smr,0);
        writes++;
    }
    restored=!manet_stream_read(smr) && manet_stream_read(p->global+0xc14/4)==0x20000;
out:
    if(attached==2) gic_v3_spi_detach(B3_CB2);
    if(attached) gic_v3_spi_detach(B3_GLOBAL);
    bool idle=b3_idle(d,B3_GLOBAL) && b3_idle(d,B3_CB2);
    ml_io_unmap(mapping,0x4000);
    bool ok=matched && restored && writes==2 && idle && b3_ok(p,&w,saved,0);
    hakios_say("manet-gpu: b3 end writes=%u matched=%u restored=%u idle=%u irq=%u fsr=%#x ok=%u translation=0\n",
        writes,(unsigned)matched,(unsigned)restored,(unsigned)idle,
        __atomic_load_n(&w.latched,__ATOMIC_ACQUIRE),p->faults,(unsigned)ok);
    return ok;
}
