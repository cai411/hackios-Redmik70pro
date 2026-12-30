/* First prove reverse DMA overwrites 512 distinct destination words. */
    ring[1364]=c53_pkt(0x3d,514);ring[1365]=0x61049400;ring[1366]=0;
    for(unsigned i=0;i<512;i++)ring[1367+i]=0x36000000u+i;
    if(!c1_submit(a,1879,17))return false;
    for(unsigned i=0;i<512;i++)if(s[256+i]!=0x36000000u+i || d[i]==s[256+i])return false;
    c6a_copy(ring+1884,0x61048600,0x61049400);
    if(!c1_submit(a,1890,18))return false;
    equal=0;
    for(unsigned i=0;i<512;i++)equal+=s[256+i]==d[i];
    hakios_say("manet-gpu: c7 reverse=%u distinct=512\n",equal);
    if(equal!=512 || !c4_scan(s,9,0xff168516))return false;
    const unsigned colors[]={0xff377c37,0xff49ad49,0xff6be26b};
    unsigned pos7=1895,verified=0;
    for(unsigned k=0;k<3;k++){
        if(!c53_ready(a) || c53_result[160+k])return false;
        uint32_t *p=ring+pos7;
        c6_direct(p,colors[k]&255,(colors[k]>>8)&255);
        if(p[13]!=0x488c0101 || p[15]!=0x408c0001 || p[17]!=0x48840001 ||
           p[16]!=0xf03080 || p[18]!=0xf03080 || p[31]!=0x61049400 ||
           p[47]!=c53_pkt(0x2c,1) || p[48]!=3)return false;
        if(k==1){p[16]|=8;p[18]|=8;}
        if(k==2)p[14]=1u|(1u<<6)|(1u<<19);
        /* Drain before CCU clean. Request an independent RB_DONE_TS write.
         * Keep all waits on the host bounded. */
        p[49]=c53_pkt(0x26,0);
        p[50]=c53_pkt(0x46,1);p[51]=0x21;
        p[52]=c53_pkt(0x26,0);
        p[53]=c53_pkt(0x46,4);p[54]=0x08000016;
        p[55]=0x61048280+4*k;p[56]=0;p[57]=0x75070000u+k;
        p[58]=c53_pkt(0x26,0);
        p[59]=c53_pkt(0x46,1);p[60]=0x32;
        p[61]=c53_pkt(0x26,0);
        c6_counts(x5_gx,before);
        if(!c1_submit(a,pos7+62,19+k) || !c53_ready(a))return false;
        pos7+=67;
        c6_counts(x5_gx,after);
        bool ack=f5_poll(c53_result+160+k,0xffffffffu,0x75070000u+k,500);
        unsigned changed=0;
        for(unsigned i=0;i<512;i++)changed+=s[256+i]!=d[i];
        hakios_say("manet-gpu: c7 path=%u ack=%u marker=%#x diff=%u blocks=%u hit=%u read=%u write=%u drop=%u\n",
            k,(unsigned)ack,c53_result[160+k],changed,after[0]-before[0],after[1]-before[1],
            after[2]-before[2],after[3]-before[3],after[4]-before[4]);
        unsigned result=c4_scan(s,10+k,colors[k]);
        if(!ack || !result)return false;
        if(result==2 && changed==512)verified|=1u<<k;
        for(unsigned i=0;i<128;i++)if(c53_result[256+i] || d[512+i])return false;
    }
    hakios_say("manet-gpu: c7 mask=%#x\n",verified);
    return verified!=0;
}
