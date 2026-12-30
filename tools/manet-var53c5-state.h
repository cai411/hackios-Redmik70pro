/* Two independent readbacks into the owned result page, away from RPTR and fences. */
static bool c5_state(struct b5f_state *a,uint32_t *ring,unsigned pos,unsigned fence)
{
    const unsigned regs[]={0x980,0x8c00,0x8c17,0x8c18,0x8c1a,0x8406,0x8c2c,0x8c2d};
    unsigned offset=fence==8?64:96;
    volatile uint32_t *p=c53_result+offset;
    for(unsigned i=0;i<8;i++){
        if(p[i])return false;
        ring[pos++]=c53_pkt(0x3e,3);ring[pos++]=regs[i];
        ring[pos++]=0x61048000+4*(offset+i);ring[pos++]=0;
    }
    if(!c1_submit(a,pos,fence))return false;
    b53_fence(NULL);
    hakios_say("manet-gpu: c5 regs=%u count=%#x ctl=%#x fmt=%#x base=%#x pitch=%#x br=%#x red=%#x green=%#x\n",
        fence,p[0],p[1],p[2],p[3],p[4],p[5],p[6],p[7]);
    return true;
}
static bool c5_run(struct b5f_state *a,uint32_t *ring,volatile uint32_t *s)
{
    if(!c5_state(a,ring,900,8) || !c53_ready(a))return false;
    volatile uint32_t *gx=x5_gx;
    unsigned before=gx[0x50f];
    /* Standard A7xx PERFCTR SRAM init. Poll on the host with a bound. */
    ring[937]=0x40000001u|(0x50eu<<8)|((1u^__builtin_parity(0x50eu))<<27);
    ring[938]=1;
    ring[939]=c53_pkt(0x46,1);ring[940]=0x33;
    if(!c1_submit(a,941,9) || !c53_ready(a))return false;
    bool ready=f5_poll(gx+0x50f,1,1,500);
    if(!c53_ready(a))return false;
    hakios_say("manet-gpu: c5 sram=%u before=%#x after=%#x status=%#x\n",
        (unsigned)ready,before,gx[0x50f],gx[0x210]);
    if(!ready)return false;
    /* Full pinned SnapMetal preamble, including sync to BR, no IB or page switch. */
    memcpy(ring+946,c53_fill_words,164*4);
    ring[946+115+20]=0x61;ring[946+115+21]=0xca;ring[946+115+22]=0x61;
    memcpy(ring+1110,ring+716,5*4);
    if(!c1_submit(a,1115,10))return false;
    unsigned result=c4_scan(s,4,0xff61ca61);
    return result && c5_state(a,ring,1120,11) && result==2;
}
