static bool c9_pas(void)
{
#ifndef B53_HOST
    extern boolean_t pmap_valid_page(ppnum_t);
    unsigned managed=pmap_valid_page((ppnum_t)(0x9b098000ULL>>14));
    const unsigned cmds[]={1,2,5,6,7};
    unsigned available=0;
    uint64_t answer=0;
    int rc=0;
    for(unsigned i=0;i<5;i++){
        answer=0;
        rc=hakios_scm_call(SCM_FAST|SCM_64|SCM_SIP|SCM_IS_CALL_AVAILABLE,
            SCM_ONE_VALUE,SCM_SIP|SCM_CALL(2,cmds[i]),0,0,&answer);
        if(rc)break;
        if(answer)available|=1u<<i;
    }
    answer=0;
    if(!rc && (available&16))
        rc=hakios_scm_call(SCM_64|SCM_SIP|SCM_PAS_IS_SUPPORTED,SCM_ONE_VALUE,13,0,0,&answer);
    hakios_say("manet-gpu: c9 zap managed=%u avail=%#x rc=%d pas13=%#x auth=0\n",
        managed,available,rc,(unsigned)answer);
    return rc!=2 && rc!=SCM_GAVE_UP;
#else
    return true;
#endif
}
static bool c9_cold(struct b5f_state *a,uint32_t *ring,volatile uint32_t *s)
{
    volatile uint32_t *gx=x5_gx;
    if(!c53_ready(a))return false;
    unsigned en=gx[0x3cc0],sel=gx[0x3cc2],cfg=0x17164e4f;
    bool free_slots=!(en&15),ok=false,restored=false;
    if(free_slots){
        c53_put(gx+0x3cc2,cfg);
        if(gx[0x3cc2]!=cfg)goto restore;
        c53_put(gx+0x3cc0,en|15);
        if(gx[0x3cc0]!=(en|15))goto restore;
    }
    hakios_say("manet-gpu: c9 first enabled=%u irq=%#x status=%#x\n",
        (unsigned)free_slots,gx[0x201],gx[0x210]);
    /* Retain the two original submit offsets. Move the color clean to fence 6.
     * Both submit fences still issue CACHE_CLEAN. */
    memcpy(ring+662,c53_fill_words+115,44*4);
    ring[706]=c53_pkt(0x26,0);
    ring[707]=c53_pkt(0x10,3);ring[708]=ring[709]=ring[710]=0;
    ring[716]=c53_pkt(0x46,1);ring[717]=0x21;
    ring[718]=c53_pkt(0x46,1);ring[719]=0x32;
    ring[720]=c53_pkt(0x26,0);
    for(unsigned k=0;k<4;k++){
        if(!c53_ready(a))goto restore;
        unsigned delta[4]={0};
        if(free_slots)for(unsigned j=0;j<4;j++)delta[j]=gx[0x3cc4+j];
        if(k==0 || k==2){
            if(!c1_submit(a,k?721:711,k?6:5))goto restore;
        }else{
            for(unsigned i=0;i<20;i++)f5_wait();
        }
        if(!c53_ready(a))goto restore;
        if(free_slots)for(unsigned j=0;j<4;j++)delta[j]=gx[0x3cc4+j]-delta[j];
        unsigned irq=gx[0x201];
        hakios_say("manet-gpu: c9 sample=%u wb=%u rb=%u w0=%u w1=%u irq=%#x status=%#x\n",
            k,delta[0],delta[1],delta[2],delta[3],irq,gx[0x210]);
        if(!c4_scan(s,k==0?1:k==2?2:20+k,0xff398039) || (irq&(1u<<28)))goto restore;
    }
    ok=true;
restore:
    if(c53_ready(a)){
        if(free_slots && gx[0x3cc2]==cfg){
            if(gx[0x3cc0]==(en|15))c53_put(gx+0x3cc0,en);
            if(gx[0x3cc0]==en)c53_put(gx+0x3cc2,sel);
        }
        restored=gx[0x3cc0]==en && gx[0x3cc2]==sel;
    }
    hakios_say("manet-gpu: c9 restored=%u ok=%u\n",(unsigned)restored,(unsigned)ok);
    return ok && restored;
}
