/* Direct CP mode: no IFPC feature was sent. The configured idle level
 * is ACTIVE (0), not IFPC (3). Never read GX after releasing OOB. */
static bool c15_clean(struct b5f_state *a)
{
    return c53_bound && !c9a_owned && x5_owned(a) && c53_bank(a,0x27) &&
        !a->s[0x48/4] && !(a->cb[0x58/4]&~0x400u) &&
        !__atomic_load_n(&a->w->latched,__ATOMIC_ACQUIRE) &&
        !(a->g[0x16648/4]&0x80000e00u);
}
static void c15_snapshot(struct b5f_state *a,unsigned stage)
{
    volatile uint32_t *g=a->g,*h=a->h;
    hakios_say("manet-gpu: c15 stage=%u level=%#x gfx=%#x busy=%#x busy2=%#x irq=%#x cmd=%u/%u msg=%u/%u\n",
        stage,g[0x163b0/4],g[0x16340/4],g[0x26c30/4],g[0x26c34/4],g[0x16648/4],
        h[16],h[17],h[28],h[29]);
}
static bool c15_prepare(struct b5f_state *a)
{
    volatile uint32_t *g=a->g,*h=a->h,*tx=h+212+228,*rx=h+1236+24;
    const uint32_t cmd[]={0x700321,1,1,0xfafafafa};
    c15_snapshot(a,1);
    if(!f5_poll(g+0x163b0/4,0xffffffffu,0,1000) || !c15_clean(a) ||
       h[16]!=228 || h[17]!=228 || h[28]!=24 || h[29]!=24 ||
       g[0x16340/4]==0xffffffffu || g[0x26c1c/4])return false;
    for(unsigned i=0;i<4;i++)if(tx[i] || rx[i])return false;
    unsigned count=g[0x16100/4];
    hakios_say("manet-gpu: c15 counter=%#x request=%#x freq=1 bw=1\n",count,cmd[0]);
    if(count==0xffffffffu || !c15_clean(a))return false;
    f5_wr(g+0x16100/4,0);
    if(g[0x16100/4] || !c15_clean(a))return false;
    for(unsigned i=0;i<4;i++)tx[i]=cmd[i];
    b53_fence(NULL);
    for(unsigned i=0;i<4;i++)if(tx[i]!=cmd[i])return false;
    if(!c15_clean(a) || h[16]!=228 || h[17]!=228 || h[28]!=24 || h[29]!=24)return false;
    h[17]=232;b53_fence(NULL);
    f5_wr(g+0x16650/4,1);
    for(unsigned i=0;i<1000 && h[29]==24;i++){
        if(!c15_clean(a))break;
        f5_wait();
    }
    b53_fence(NULL);
    c15_snapshot(a,2);
    unsigned head=rx[0];
    hakios_say("manet-gpu: c15 ack=%#x echo=%#x status=%#x\n",head,rx[1],rx[2]);
    if(!c15_clean(a) || h[16]!=232 || h[17]!=232 || h[28]!=24 || h[29]!=28 ||
       ((head&0xfffff)!=0x10321 && (head&0xfffff)!=0x10421) ||
       rx[1]!=cmd[0] || rx[2] || rx[0]!=head)return false;
    h[28]=28;b53_fence(NULL);
    if(!c15_clean(a) || h[28]!=28 || h[29]!=28)return false;
    /* Gen7 direct GMU post-notify AHB fence and Qactive sequence. */
    f5_wr(g+0x26c40/4,0);
    f5_wr(g+0x163c4/4,1);
    bool idle=f5_poll(g+0x26c30/4,1u<<30,0,1000);
    bool off=f5_poll(g+0x16340/4,1,1,1000);
    c15_snapshot(a,3);
    return idle && off && c15_clean(a) && f5_active(a,0) && j5_off(a) &&
        !(g[0x26c30/4]&(1u<<30)) && h[16]==232 && h[17]==232 && h[28]==28 && h[29]==28;
}
