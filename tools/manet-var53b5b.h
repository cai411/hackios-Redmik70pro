/* Only the two global registers have known zero initial values.
 * Capture the banked TCR views without ever writing either. */
static bool b5_format(struct b53_ro *p,struct b3_watch *w,const uint64_t *saved)
{
    volatile uint32_t *r[2]={(volatile uint32_t *)(p->global+0x1808/4),
                             (volatile uint32_t *)(p->global+0x1008/4)};
    const unsigned order[]={0,1,1,0};
    const uint32_t value[]={1,0x1f300,0,0};
    struct b5_view prior,now;
    if(saved[0] || saved[1] || !b5_read(p,w,&prior) || b5_diff(saved,prior.v)) return false;
    hakios_say("manet-gpu: b5b begin tcr2=%#x tcr=%#x\n",(unsigned)saved[2],(unsigned)saved[3]);
    for(unsigned n=0;n<4;n++){
        unsigned i=order[n];
        hakios_say("manet-gpu: b5b intent=%u field=%u old=%#x target=%#x\n",
                   n,i,(unsigned)prior.v[i],value[n]);
        if(!b5_read(p,w,&now) || b5_diff(prior.v,now.v)) return false;
        b5_write(r[i],value[n]);
        if(!b5_read(p,w,&now)) return false;
        unsigned delta=b5_diff(prior.v,now.v);
        hakios_say("manet-gpu: b5b read=%u got=%#x delta=%#x tcr2=%#x tcr=%#x\n",
                   n,(unsigned)now.v[i],delta,(unsigned)now.v[2],(unsigned)now.v[3]);
        if(now.v[i]!=value[n] || delta!=(1u<<i)) return false;
        prior=now;
    }
    if(!b5_read(p,w,&now) || b5_diff(saved,now.v)) return false;
    hakios_say("manet-gpu: b5b end exact=1 translation=0\n");
    return true;
}
