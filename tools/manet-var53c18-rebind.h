/* Reattach the same pinned tables once. All exact SID matches stay installed.
 * Leave both engines stopped on any incomplete restore. */
static bool c18_rebind(struct b5f_state *a,struct j5_power *q)
{
    volatile uint32_t *cb[2]={a->cb-0x2000/4,a->cb};
    unsigned blocked=0x23,disabled=3;
    if(c16_warm!=1 || !a->removed || !a->drained ||
       !c17_guard(a,q,0,blocked,disabled,3) || cb[0][0x7f4/4] || cb[1][0x7f4/4] ||
       !y5_check() || !b53_walk(manet_pool.mem) ||
       a->root!=(kvtophys(manet_pool.mem[8])|(2ULL<<48)))return false;
    hakios_say("manet-gpu: c18 detached=1 tables=2 pinned=1\n");
    a->removed=a->drained=0;
    volatile uint32_t *regs[]={cb[0]+8,cb[1]+8,cb[1]+10};
    const uint64_t values[]={y5_pa(0),a->root,2ULL<<48};
    for(unsigned i=3;i;i--){
        if(!c17_guard(a,q,0,blocked,disabled,i))return false;
        f5_root(regs[i-1],values[i-1]);
        c17_cleared=i-1;
        if(!c17_guard(a,q,0,blocked,disabled,i-1))return false;
        hakios_say("manet-gpu: c18 roots=%u\n",4-i);
    }
    for(unsigned i=0;i<2;i++){
        if(!c17_guard(a,q,0,blocked,3,0))return false;
        f5_wr(cb[i]+0x610/4,i*2);
        f5_wr(cb[i]+0x7f0/4,0xffffffffu);
        bool sync=f5_poll(cb[i]+0x7f4/4,1,0,500);
        if(!sync || cb[i][0x7f4/4] || !c17_guard(a,q,0,blocked,3,0))return false;
        hakios_say("manet-gpu: c18 cb=%u sync=1\n",2*i);
    }
    for(unsigned i=0;i<2;i++){
        if(!c17_guard(a,q,0,blocked,disabled,0))return false;
        f5_wr(cb[i],0x27);
        disabled&=~(1u<<i);
        if(!c17_guard(a,q,0,blocked,disabled,0))return false;
        hakios_say("manet-gpu: c18 cb=%u enabled=1\n",2*i);
    }
    const unsigned sid[]={0,1,5};
    for(unsigned i=0;i<3;i++){
        if(!c17_guard(a,q,0,blocked,0,0) || cb[0][0x7f4/4] || cb[1][0x7f4/4])return false;
        f5_wr(a->s+0xc00/4+sid[i],i==2?2:0);
        blocked&=~(1u<<sid[i]);
        if(!c17_guard(a,q,0,blocked,0,0))return false;
        hakios_say("manet-gpu: c18 sid=%u cb=%u\n",sid[i],i==2?2u:0u);
    }
    if(!c15a_guard(a,q) || !y5_check() || !b53_walk(manet_pool.mem))return false;
    c17_seen=c17_samples=0;
    hakios_say("manet-gpu: c18 rebound=1 reset=1 gx_off=1\n");
    return true;
}
