/* var53b4: compare two fields in disabled CB2. No bank type, root,
 * TLB, ASID, or translation changes. This does not confer ownership. */
static __attribute__((noinline)) void b4_field_write(volatile uint32_t *reg,uint32_t v)
{
#ifdef B53_HOST
    b4_mock_write(reg,v);
#else
    *reg=v;
    __asm__ volatile("dsb sy" ::: "memory");
#endif
}
static bool b4_same(struct b53_ro *p,struct b3_watch *w,const uint64_t *saved,
    const uint32_t expected[2])
{
    return b3_ok(p,w,saved,B3_MATCH) &&
        manet_stream_read(p->cb+4)==saved[2] &&
        manet_stream_read(p->cb+12)==saved[3] &&
        manet_stream_read(p->cb+15)==saved[7] &&
        manet_stream_read(p->cb+14)==expected[0] &&
        manet_stream_read(p->cb+1)==expected[1] &&
        b53_guard(p) && !__atomic_load_n(&w->latched,__ATOMIC_ACQUIRE);
}
static bool b4_fields(struct b53_ro *p,struct b3_watch *w,const uint64_t *saved)
{
    volatile uint32_t *reg[2]={(volatile uint32_t *)(p->cb+14),
        (volatile uint32_t *)(p->cb+1)};
    const uint32_t old[2]={(uint32_t)saved[6],(uint32_t)saved[8]};
    const uint32_t goal[2]={(old[0]&0xffff0000u)|0xff44u,old[1]|0x32bu};
    uint32_t expect[2]={old[0],old[1]};
    unsigned changed=0,accepted=0,reverted=0;
    if(saved[0] || saved[1] || old[0]==0xffffffffu || old[1]==0xffffffffu ||
        !b4_same(p,w,saved,expect)) return false;
    hakios_say("manet-gpu: b4 begin disabled=1 blocked=1 mask=0x32b\n");
    for(unsigned i=0;i<2;i++){
        if(!b4_same(p,w,saved,expect)) break;
        if(old[i]!=goal[i]){
            changed|=1u<<i;
            b4_field_write(reg[i],goal[i]);
            uint32_t got=manet_stream_read(reg[i]);
            if(got==old[i]){
                reverted|=1u<<i;
                break;
            }
            /* An unrecognised partial readback is not ours to overwrite. */
            if(got!=goal[i]) break;
            expect[i]=goal[i];
        }
        if(!b4_same(p,w,saved,expect)) break;
        accepted|=1u<<i;
    }
    for(unsigned i=2;i--;){
        if(!(changed&(1u<<i)) || (reverted&(1u<<i))) continue;
        if(expect[i]!=goal[i] || !b4_same(p,w,saved,expect)) break;
        b4_field_write(reg[i],old[i]);
        expect[i]=old[i];
        if(!b4_same(p,w,saved,expect)) break;
        reverted|=1u<<i;
    }
    bool exact=changed==reverted && b4_same(p,w,saved,old);
    bool ok=exact && accepted==3;
    hakios_say("manet-gpu: b4 end changed=%u accepted=%u reverted=%u exact=%u ok=%u translation=0\n",
        changed,accepted,reverted,(unsigned)exact,(unsigned)ok);
    return ok;
}
