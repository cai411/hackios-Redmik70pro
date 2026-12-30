/* Disabled-bank format trial only. Read the full register view before
 * each change, since a format change may affect what the same offset reads. */
struct b5_view { uint64_t v[10]; };
static bool b5_read(struct b53_ro *p,struct b3_watch *w,struct b5_view *out)
{
    if(!b53_guard(p) || p->global[0]!=0x290406) return false;
    for(unsigned i=0;i<24;i++)
        if(manet_stream_read(p->global+0x800/4+i)!=(i==5 ? B3_MATCH : 0) ||
            manet_stream_read(p->global+0xc00/4+i)!=0x20000) return false;
    volatile const uint32_t *c=p->cb;
    *out=(struct b5_view){{manet_stream_read(p->global+0x1808/4),
        manet_stream_read(p->global+0x1008/4),manet_stream_read(c+4),
        manet_stream_read(c+12),b3_root((volatile const uint64_t *)(c+8)),
        b3_root((volatile const uint64_t *)(c+10)),manet_stream_read(c+14),
        manet_stream_read(c+15),manet_stream_read(c+1),manet_stream_read(c)}};
    return !(out->v[9]&1) && b53_guard(p) &&
        !__atomic_load_n(&w->latched,__ATOMIC_ACQUIRE);
}
static unsigned b5_diff(const uint64_t *a,const uint64_t *b)
{
    unsigned bits=0;
    for(unsigned i=0;i<10;i++) if(a[i]!=b[i]) bits|=1u<<i;
    return bits;
}
static __attribute__((noinline)) void b5_write(volatile uint32_t *r,uint32_t v)
{
#ifdef B53_HOST
    b5_mock_write(r,v);
#else
    *r=v;
    __asm__ volatile("dsb sy" ::: "memory");
#endif
}
static bool b5_format(struct b53_ro *p,struct b3_watch *w,const uint64_t *saved)
{
    volatile uint32_t *r[4]={(volatile uint32_t *)(p->global+0x1808/4),
        (volatile uint32_t *)(p->global+0x1008/4),(volatile uint32_t *)(p->cb+4),
        (volatile uint32_t *)(p->cb+12)};
    uint64_t pa=kvtophys(manet_pool.mem[8]);
    ArmSmmu4KConfig cfg={32,36,pa,138};
    ArmSmmu4KResult layout={pa,0xff44,6,138,1,0};
    ArmSmmu4KContextConfig ctx={.lower=&cfg,.lower_tables=&layout,.id0=0x4c017e18,
        .id2=0x5511,.asid=2,.coherent_walk=1};
    ArmSmmu4KContextImage image;
    struct b5_view state[5],check;
    if(saved[0] || saved[1] || ArmSmmu4KEncodeContext(&ctx,&image) ||
        !b5_read(p,w,state) || b5_diff(saved,state[0].v)) return false;
    const uint32_t goal[]={image.cba2r,image.cbar,image.tcr2,image.tcr};
    unsigned changed=0,accepted=0,restored=0,views=0,depth=0;
    hakios_say("manet-gpu: b5 begin reset=1 blocked=1 disabled=1\n");
    for(unsigned i=0;i<4;i++){
        if(!b5_read(p,w,&check) || b5_diff(check.v,state[i].v)) break;
        if(state[i].v[i]!=goal[i]){
            changed|=1u<<i;
            b5_write(r[i],goal[i]);
        }
        if(!b5_read(p,w,&state[i+1])) break;
        uint32_t got=(uint32_t)state[i+1].v[i];
        unsigned delta=b5_diff(state[i].v,state[i+1].v);
        views|=delta&~(1u<<i);
        hakios_say("manet-gpu: b5 step=%u delta=%#x target=%#x maskdiff=%#x\n",
            i,delta,goal[i],got^goal[i]);
        /* TCR2 TBI read-as-one is permitted by ArmSmmu4K. */
        if(got!=goal[i] && !(i==2 && ((got^goal[i])&~0x60u)==0)){
            if(!delta) restored|=1u<<i;
            break;
        }
        if(delta & (3u & ~(1u<<i))) break;
        depth=i+1;
        if(!b5_read(p,w,&check) || b5_diff(check.v,state[depth].v)) break;
        if(i>=2 && (delta&~(1u<<i))) break;
        accepted|=1u<<i;
    }
    while(depth){
        unsigned i=depth-1;
        if(!b5_read(p,w,&check) || b5_diff(check.v,state[depth].v)) break;
        if(changed&(1u<<i)) b5_write(r[i],(uint32_t)state[i].v[i]);
        if(!b5_read(p,w,&check) || b5_diff(check.v,state[i].v)) break;
        restored|=changed&(1u<<i);
        depth--;
    }
    bool exact=changed==restored && b5_read(p,w,&check) && !b5_diff(saved,check.v);
    bool ok=exact && accepted==15;
    hakios_say("manet-gpu: b5 end changed=%u accepted=%u restored=%u views=%#x exact=%u ok=%u translation=0\n",
        changed,accepted,restored,views,(unsigned)exact,(unsigned)ok);
    return ok;
}
