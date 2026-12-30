/* Terminal stop only. Never free the pool, remove an exact FAULT match,
 * drop clocks, or run the old CB2-only shutdown after this point. */
static bool c17_guard(struct b5f_state *a,struct j5_power *q,unsigned req,
                      unsigned blocked,unsigned disabled,unsigned cleared)
{
    volatile uint32_t *s=a->s,*c=a->cb,*b=c-0x2000/4;
    if(!c16_warm || !a->reset || !c15_prepared || !c15_retired || !c53_bound ||
       !f5_clean(a) || !j5_off(a) || a->g[0x16000/4]!=1 || a->g[0x163b0/4]!=15 ||
       a->g[0x26c1c/4] || (a->g[0x16648/4]&0x80000e00u) ||
       !q->configured || q->r[257]>1 || q->r[4]==0xffffffffu || !(q->r[4]&65536) ||
       a->bus[0]!=req || a->bus[1]>3 || (req && !(a->bus[1]&req)) ||
       s[0]!=0x290406 || (b[0x58/4]&~0x400u))return false;
    for(unsigned i=0;i<24;i++){
        unsigned match=i<2 || i==5?(0x80000000u|i):0;
        unsigned route=i<2?0: i==5?2:0x20000;
        if(blocked&(1u<<i))route=0x20000;
        if(s[0x800/4+i]!=match || s[0xc00/4+i]!=route)return false;
    }
    return c53_bank(a,(disabled&1)?0:0x27) && f5_image(a,(disabled&2)?0:0x27) &&
        c17_cleared==cleared && f5_clean(a);
}
static void c17_stop(struct b5f_state *a,struct j5_power *q)
{
    volatile uint32_t *bus=a->bus,*cb[2]={a->cb-0x2000/4,a->cb};
    if(!c15a_guard(a,q) || !c17_guard(a,q,0,0,0,0) || !y5_check() ||
       c53_result[0]!=1415 || c53_result[1]!=69 || c53_result[193]!=68)return;
    unsigned base=bus[1];
    hakios_say("manet-gpu: c17 samples=%u seen=%#x base=%#x\n",c17_samples,c17_seen,base);
    if(c17_seen&~15u || base>3 || c17_samples!=4096)return;
    unsigned low=(~base)&3;
    if(c17_seen&1)low=3;
    if(c17_seen&2)low|=2;
    if(c17_seen&4)low|=1;
    for(unsigned bit=1;bit<=2;bit++){
        f5_wr(bus,bit);
        bool hit=bus[0]==bit && f5_poll(bus+1,bit,bit,500);
        unsigned ack=bus[1];
        hakios_say("manet-gpu: c17 req=%u ack=%#x hit=%u\n",bit,ack,(unsigned)hit);
        if(!hit || ack>3 || !(ack&bit) || !c17_guard(a,q,bit,0,0,0))return;
        if(bit==1 && !(ack&2))low|=2;
    }
    for(unsigned i=0;i<32;i++){
        f5_wait();
        if(!c17_guard(a,q,2,0,0,0))return;
    }
    hakios_say("manet-gpu: c17 quiet=32 low=%#x\n",low);
    if(low!=3)return;
    a->drained=1;
    unsigned blocked=0,disabled=0;
    const unsigned sid[]={1,0,5};
    for(unsigned i=0;i<3;i++){
        if(!c17_guard(a,q,2,blocked,0,0))return;
        f5_wr(a->s+0xc00/4+sid[i],0x20000);
        blocked|=1u<<sid[i];
        if(!c17_guard(a,q,2,blocked,0,0))return;
        hakios_say("manet-gpu: c17 fault_mask=%#x\n",blocked);
    }
    /* Do not detach either root until both ASIDs have synchronized. */
    for(unsigned i=0;i<2;i++){
        if(!c17_guard(a,q,2,blocked,disabled,0))return;
        f5_wr(cb[i],0);
        disabled|=1u<<i;
        if(!c17_guard(a,q,2,blocked,disabled,0))return;
        f5_wr(cb[i]+0x610/4,i*2);
        f5_wr(cb[i]+0x7f0/4,0xffffffffu);
        bool synced=f5_poll(cb[i]+0x7f4/4,1,0,500);
        hakios_say("manet-gpu: c17 cb=%u sync=%u status=%#x\n",i*2,(unsigned)synced,cb[i][0x7f4/4]);
        if(!synced || cb[i][0x7f4/4] || !c17_guard(a,q,2,blocked,disabled,0))return;
    }
    for(unsigned i=0;i<3;i++){
        if(!c17_guard(a,q,2,blocked,3,i))return;
        f5_root(cb[i!=0]+(i==2?10:8),0);
        c17_cleared=i+1;
        if(!c17_guard(a,q,2,blocked,3,i+1))return;
        hakios_say("manet-gpu: c17 cleared=%u\n",i+1);
    }
    f5_wr(bus,0);
    for(unsigned i=0;i<32;i++){
        f5_wait();
        if(!c17_guard(a,q,0,blocked,3,3) || cb[0][0x7f4/4] || cb[1][0x7f4/4])return;
    }
    a->removed=1;
    hakios_say("manet-gpu: c17 detached=1 fault_mask=%#x halt=%#x ack=%#x pinned=1\n",blocked,bus[0],bus[1]);
}
