static unsigned c4_scan(volatile uint32_t *s,unsigned stage,unsigned color)
{
    b53_fence(NULL);
    unsigned extra=0,match=0,changed=0,nz=0,rows=0;
    for(unsigned i=0;i<1024;i++){
        unsigned v=s[i];
        if(i<256 || i>=768){extra+=v!=(i?0:0xa7500001u);continue;}
        unsigned j=i-256,seed=0x5a000000u+j;
        match+=v==(stage?color:seed);
        if(v!=seed){changed++;rows|=1u<<(j/64);}
        nz+=v!=0;
    }
    hakios_say("manet-gpu: c4 stage=%u match=%u changed=%u nz=%u rows=%#x extra=%u first=%#x last=%#x\n",
        stage,match,changed,nz,rows,extra,s[256],s[767]);
    hakios_say("manet-gpu: c4 samples=%u %#x %#x %#x %#x %#x %#x %#x %#x\n",
        stage,s[256],s[320],s[384],s[448],s[512],s[576],s[640],s[704]);
    return extra?0:match==512?2:1;
}
static bool c4_pixel(struct b5f_state *a,uint32_t *ring,volatile uint32_t *s)
{
    _Static_assert(sizeof(c53_fill_words)==164*4,"context span");
    ring[24]=c53_pkt(0x3d,514);ring[25]=0x61049400;ring[26]=0;
    for(unsigned i=0;i<512;i++)ring[27+i]=0x5a000000u+i;
    if(!c1_submit(a,539,3) || c4_scan(s,0,0)!=2)return false;
    memcpy(ring+544,c53_fill_words+2,113*4);
    if(!c1_submit(a,657,4))return false;
    memcpy(ring+662,c53_fill_words+115,49*4);
    if(!c1_submit(a,711,5) || !c4_scan(s,1,0xff398039))return false;
    /* Isolate cache visibility before changing thread selection. */
    ring[716]=c53_pkt(0x46,1);ring[717]=0x21;
    ring[718]=c53_pkt(0x46,1);ring[719]=0x32;
    ring[720]=c53_pkt(0x26,0);
    if(!c1_submit(a,721,6) || !c4_scan(s,2,0xff398039))return false;
    /* BR only, concurrent binning disabled, no BV rendezvous. */
    memcpy(ring+726,c53_fill_words,164*4);
    ring[727]=0x08000001;
    ring[726+115+20]=0x27;ring[726+115+21]=0xb4;ring[726+115+22]=0x27;
    memcpy(ring+890,ring+716,5*4);
    if(!c1_submit(a,895,7))return false;
    return c4_scan(s,3,0xff27b427)==2;
}
