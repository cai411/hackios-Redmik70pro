/* Called once, with the first slumber fully validated and CM3 still reset.
 * Retain every allocation. Reuse only the two drained HFI queues. */
#ifndef B53_HOST
extern bool manet_c16_front(volatile uint32_t *);
#endif
static bool c16_restart(struct b5f_state *a,struct j5_power *power)
{
    volatile uint32_t *g=a->g,*h=a->h;
    if(c16_warm || !c15a_guard(a,power) || !y5_check() || u5_count ||
       h[16]!=232 || h[17]!=232 || h[28]!=28 || h[29]!=28 ||
       c53_result[0]!=1415 || c53_result[1]!=69 || c53_result[193]!=68)return false;
    unsigned retained=g[0x16738/4];
    if(retained==0xffffffffu || !c15a_transition(a,power,2))return false;
    for(unsigned i=0;i<10;i++)f5_wait();
    if(!c15a_guard(a,power) || power->r[257] || (power->r[4]&65536) ||
       g[0x26c1c/4] || g[0x16614/4]!=0x60020000 || g[0x16610/4]!=1)return false;
    hakios_say("manet-gpu: c16 wake=1 retained=%#x init=%#x hfi=%#x/%#x\n",
        retained,g[0x16070/4],g[0x16618/4],g[0x16600/4]);
#ifndef B53_HOST
    if(h[1]!=210 || h[4]!=17 || h[7]!=0x60020350 || h[19]!=0x60021350 ||
       !manet_c16_front(c53_result+1))return false;
#else
    c16_mock_restart();
    memset((void *)x5_gx,0,65536*4);
    x5_gx[GEN7_RBBM_CGC_P2S_STATUS]=1;
#endif
    if(!f5_active(a,1) || !j5_off(a) || !c53_bank(a,0x27))return false;
    for(unsigned i=212;i<2260;i++)h[i]=0;
    h[16]=0;h[17]=0;h[28]=0;h[29]=0;
    b53_fence(NULL);
    for(unsigned i=212;i<2260;i++)if(h[i])return false;
    if(h[16] || h[17] || h[28] || h[29])return false;
    for(unsigned i=0;i<2048;i++)c53_result[i]=0;
    memset((void *)(y5_base+36*4096),0,32768);
    memset((void *)(y5_base+34*4096),0,4096);
#ifndef B53_HOST
    FlushPoC_DcacheRegion(y5_base+36*4096,32768);
    FlushPoC_DcacheRegion(y5_base+34*4096,4096);
#endif
    b53_fence(NULL);
    if(!y5_check() || !c15a_guard(a,power))return false;
    c16_warm=true;
    c16_log=retained;
    a->reset=a->fw=a->hfi=a->ack=a->value=0;
    c15_retired=c15_prepared=false;
    bool staged=f5_stage(a);
    hakios_say("manet-gpu: c16 staged=%u init=%#x hfi=%#x/%#x ctrl=%#x gfx=%#x\n",
        (unsigned)staged,g[0x16070/4],g[0x16618/4],g[0x16600/4],g[0x16000/4],g[0x16340/4]);
    return staged && f5_active(a,1) && j5_off(a) && c53_bank(a,0x27) &&
        f5_route(a,2) && f5_image(a,0x27) && !a->bus[0];
}
