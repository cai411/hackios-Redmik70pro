/* Never replay the reset CBAR (TYPE=stage 2). No roots published.
 * Leave four format fields in a disabled context until reboot. */
static bool b5_format(struct b53_ro *p,struct b3_watch *w,const uint64_t *saved,
                      struct b5_view *parked)
{
    volatile uint32_t *r[]={(volatile uint32_t *)(p->global+0x1808/4),
        (volatile uint32_t *)(p->global+0x1008/4),
        (volatile uint32_t *)(p->cb+4),(volatile uint32_t *)(p->cb+12)};
    const uint32_t target[]={1,0x1f300,0x38011,0x80803520};
    struct b5_view prior,now;
    if(saved[0] || saved[1] || !b5_read(p,w,&prior) || b5_diff(saved,prior.v)) return false;
    hakios_say("manet-gpu: b5c begin reset=1 disabled=1 blocked=1\n");
    for(unsigned i=0;i<4;i++){
        hakios_say("manet-gpu: b5c intent=%u target=%#x\n",i,target[i]);
        if(!b5_read(p,w,&now) || b5_diff(prior.v,now.v)) return false;
        b5_write(r[i],target[i]);
        if(!b5_read(p,w,&now)) return false;
        unsigned delta=b5_diff(prior.v,now.v);
        unsigned diff=(unsigned)now.v[i]^target[i];
        hakios_say("manet-gpu: b5c read=%u delta=%#x diff=%#x\n",i,delta,diff);
        if((delta&~(1u<<i)) || (diff&~(i==2?0x60u:0u))) return false;
        prior=now;
    }
    if(!b5_read(p,w,parked) || b5_diff(prior.v,parked->v)) return false;
    hakios_say("manet-gpu: b5c disabled=1 roots_unchanged=1 exact_restore=0\n");
    return true;
}
static bool b5_parked(struct b53_ro *p,struct b3_watch *w,const uint64_t *v)
{
    const volatile uint32_t *c=p->cb;
    return b3_ok(p,w,v,0) && manet_stream_read(c+4)==v[2] &&
        manet_stream_read(c+12)==v[3] && manet_stream_read(c+14)==v[6] &&
        manet_stream_read(c+15)==v[7] && manet_stream_read(c+1)==v[8] &&
        b3_ok(p,w,v,0);
}
