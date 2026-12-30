/* SM8650 Gen7 GBIF. Use only disabled slots and modulo-2^32 deltas.
 * Leave counter clear and power selector registers untouched. */
static bool c8_run(struct b5f_state *a,uint32_t *ring,volatile uint32_t *s)
{
    volatile uint32_t *gx=x5_gx,*d=c53_result+384;
    if(!c53_ready(a))return false;
    unsigned en=gx[0x3cc0],sel=gx[0x3cc2],cfg=sel,mask=0,slots[4]={0};
    const unsigned events[]={79,78,22,23}; /* write/read beats, AXI0/1 write requests */
    unsigned count=0,pos=2096,passed=0;
    bool restored=false,complete=false;
    for(unsigned i=0;i<4;i++)if(!(en&(1u<<i))){
        slots[count]=i;mask|=1u<<i;
        cfg=(cfg&~(255u<<(8*i)))|(events[count++]<<(8*i));
    }
    hakios_say("manet-gpu: c8 en=%#x sel=%#x cfg=%#x mask=%#x count=%u\n",en,sel,cfg,mask,count);
    if(!count || !c53_ready(a) || gx[0x3cc0]!=en || gx[0x3cc2]!=sel)return false;
    c53_put(gx+0x3cc2,cfg);
    if(gx[0x3cc2]!=cfg)goto restore;
    c53_put(gx+0x3cc0,en|mask);
    if(gx[0x3cc0]!=(en|mask))goto restore;
    for(unsigned k=0;k<7;k++){
        unsigned before[4]={0},delta[4]={0},ccu[5],post[5];
        uint32_t *p=ring+pos;
        if(k==0)p[0]=c53_pkt(0x26,0);
        else if(k==1){
            p[0]=c53_pkt(0x3d,514);p[1]=0x61049400;p[2]=0;
            for(unsigned i=0;i<512;i++)p[3+i]=0x42000000+i;
        }else if(k==2)c6a_copy(p,0x61048600,0x61049400);
        else{
            c6_direct(p,0x26,0x91);
            if(p[22]!=0xf180 || p[29]!=0x30 || p[31]!=0x61049400 ||
               p[47]!=c53_pkt(0x2c,1) || p[48]!=3)goto restore;
            if(k>=5){
                /* Same 4 B/pixel and 256 B pitch. R32_UINT, IFMT INT32. */
                p[16]=p[18]=0x07f04b80;p[22]=0xf25c;p[29]=0x4b;
                p[24]=0xff73b84d;p[25]=p[26]=p[27]=0;
            }
            if(k&1){p[47]=c53_pkt(0x10,1);p[48]=0;}
        }
        pos+=k==0?1:k==1?515:k==2?6:59;
        if(!c53_ready(a) || gx[0x3cc0]!=(en|mask) || gx[0x3cc2]!=cfg)goto restore;
        c6_counts(gx,ccu);
        for(unsigned i=0;i<count;i++)before[i]=gx[0x3cc4+slots[i]];
        bool done=c1_submit(a,pos,22+k);
        if(!c53_ready(a))goto restore;
        for(unsigned i=0;i<count;i++)delta[i]=gx[0x3cc4+slots[i]]-before[i];
        c6_counts(gx,post);
        hakios_say("manet-gpu: c8 step=%u done=%u wb=%u rb=%u w0=%u w1=%u ccu=%u\n",
            k,(unsigned)done,delta[0],delta[1],delta[2],delta[3],post[3]-ccu[3]);
        if(!done)goto restore;
        pos+=5;
        unsigned different=0,seeded=0;
        for(unsigned i=0;i<512;i++){
            different+=s[256+i]!=d[i];seeded+=s[256+i]==0x42000000+i;
        }
        if((k==1 && (different!=512 || seeded!=512)) || (k==2 && different))goto restore;
        unsigned scan=c4_scan(s,13+k,k>=5?0xff73b84d:0xff269126);
        if(!scan)goto restore;
        if((k==4 || k==6) && scan==2 && different==512)passed|=1u<<k;
        for(unsigned i=0;i<128;i++)if(c53_result[256+i] || d[512+i])goto restore;
    }
    complete=true;
restore:
    if(c53_ready(a)){
        unsigned live=gx[0x3cc0];
        if((live&mask)==mask && gx[0x3cc2]==cfg)c53_put(gx+0x3cc0,live&~mask);
        if(!(gx[0x3cc0]&mask) && gx[0x3cc2]==cfg)c53_put(gx+0x3cc2,sel);
        restored=gx[0x3cc0]==en && gx[0x3cc2]==sel;
    }
    hakios_say("manet-gpu: c8 restored=%u complete=%u pixels_mask=%#x\n",
        (unsigned)restored,(unsigned)complete,passed);
    return complete && restored && passed;
}
