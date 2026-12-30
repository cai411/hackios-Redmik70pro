/* One minimum DCVS vote followed by a bounded OOB power observation.
 * All streams except GMU SID5 stay blocked. No GX MMIO or dispatch. */
static bool v5_layout(struct b5f_state *a)
{
    static const unsigned expected[4][4]={
        {2,0x33f,0x1000,2},{15,0x339,0x1000,15},
        {16,0x178,0x8000,16},{1,0x37b,0x8000,26}};
    if(!u5_live(a) || u5_count!=4 || u5_next!=0x60052000 ||
       a->h[16]!=280 || a->h[17]!=280 || a->h[28]!=76 || a->h[29]!=76)return false;
    for(unsigned i=0;i<4;i++){
        const unsigned *d=u5_blocks[i].req,*e=expected[i];
        if(d[3]!=e[0] || d[2]!=e[1] || d[7]!=e[2] || d[5]!=e[3] || d[8])return false;
    }
    return true;
}
static bool v5_vote(struct b5f_state *a)
{
    volatile uint32_t *h=a->h,*cmd=h+212+280,*msg=h+1236+76;
    uint32_t data[]={0xc0041e,1,1,1};
    if(!v5_layout(a) || (a->g[0x16648/4]>>31))return false;
    for(unsigned i=0;i<4;i++)if(cmd[i] || msg[i])return false;
    for(unsigned i=0;i<4;i++)cmd[i]=data[i];
    b53_fence(NULL);
    for(unsigned i=0;i<4;i++)if(cmd[i]!=data[i])return false;
    if(!v5_layout(a))return false;
    h[17]=284;b53_fence(NULL);
    if(!u5_live(a))return false;
    f5_wr(a->g+0x16650/4,1);
    for(unsigned i=0;i<5000 && h[29]==76 && f5_live(a);i++)f5_wait();
    b53_fence(NULL);
    if(!u5_live(a) || h[16]!=284 || h[17]!=284 || h[28]!=76 || h[29]!=80)return false;
    unsigned head=msg[0];
    hakios_say("manet-gpu: b5v dcvs=%#x echo=%#x status=%#x\n",head,msg[1],msg[2]);
    if(((head&0xfffff)!=0x1031e && (head&0xfffff)!=0x1041e) ||
       msg[1]!=data[0] || msg[2] || msg[0]!=head || h[29]!=80)return false;
    h[28]=80;b53_fence(NULL);
    return u5_live(a) && h[28]==80 && h[29]==80;
}
static void v5_power(struct b5f_state *a)
{
    volatile uint32_t *g=a->g,*info=g+0x16648/4,*status=g+0x16340/4;
    bool vote=v5_vote(a);
    hakios_say("manet-gpu: b5v vote=%u cmd=%u/%u msg=%u/%u\n",(unsigned)vote,
        a->h[16],a->h[17],a->h[28],a->h[29]);
    if(!vote || !u5_live(a) || (*info>>31))return;
    unsigned before=*status;
    if(before==0xffffffffu || !(before&1))return;
    f5_wr(g+0x16650/4,1u<<30);
    bool ack=f5_poll(info,1u<<31,1u<<31,1000);
    unsigned irq=*info,live=*status;
    bool on=ack && (irq>>31) && irq!=0xffffffffu && !(live&3) && f5_live(a) &&
        f5_route(a,2) && f5_image(a,0x27);
    if(!f5_clock(a) || !f5_route(a,2) || !f5_image(a,0x27))return;
    f5_wr(g+0x16644/4,1u<<31);
    f5_wr(g+0x16650/4,1u<<31);
    bool off=f5_poll(status,1,1,2000);
    hakios_say("manet-gpu: b5v before=%#x ack=%u irq=%#x live=%#x on=%u release=1 after=%#x off=%u\n",
        before,(unsigned)ack,irq,live,(unsigned)on,*status,(unsigned)off);
}
