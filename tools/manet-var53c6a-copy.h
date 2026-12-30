static void c6a_copy(uint32_t *p,unsigned src,unsigned dst)
{
    p[0]=c53_pkt(0x75,5);p[1]=512;p[2]=src;p[3]=0;p[4]=dst;p[5]=0;
}
static bool c6a_run(struct b5f_state *a,uint32_t *ring,volatile uint32_t *s)
{
    volatile uint32_t *d=c53_result+384;
    for(unsigned i=256;i<1024;i++)if(c53_result[i])return false;
    c6a_copy(ring+1289,0x61049400,0x61048600);
    if(!c1_submit(a,1295,15))return false;
    unsigned equal=0,seed=0,ib=0;
    for(unsigned i=0;i<512;i++){
        unsigned v=d[i];equal+=v==s[256+i];seed+=v==0x5a000000+i;ib+=v==0xff72e372;
    }
    hakios_say("manet-gpu: c6a copy equal=%u seed=%u ib=%u first=%#x last=%#x\n",equal,seed,ib,d[0],d[511]);
    if(equal!=512)return false;
    for(unsigned i=0;i<128;i++)if(c53_result[256+i] || d[512+i])return false;
    unsigned before[5],after[5];
    c6_counts(x5_gx,before);
    unsigned pos=1300+c6_direct(ring+1300,0x16,0x85);
    ring[1331]=0x61048600;
    if(!c1_submit(a,pos,16) || !c53_ready(a))return false;
    c6_counts(x5_gx,after);
    unsigned same=0,pixels=0,extra=0;
    for(unsigned i=0;i<512;i++){same+=d[i]==s[256+i];pixels+=d[i]==0xff168516;}
    for(unsigned i=0;i<128;i++)extra+=c53_result[256+i]!=0 || d[512+i]!=0;
    hakios_say("manet-gpu: c6a alt same=%u pixels=%u extra=%u blocks=%u hit=%u read=%u write=%u drop=%u\n",
        same,pixels,extra,after[0]-before[0],after[1]-before[1],after[2]-before[2],after[3]-before[3],after[4]-before[4]);
    if(extra || !c4_scan(s,8,0xff72e372))return false;
    c6a_copy(ring+1364,0x61048600,0x61049400);
    if(!c1_submit(a,1370,17))return false;
    equal=0;
    for(unsigned i=0;i<512;i++)equal+=d[i]==s[256+i];
    hakios_say("manet-gpu: c6a reverse equal=%u\n",equal);
    return c4_scan(s,9,0xff168516)==2 && equal==512 && pixels==512;
}
