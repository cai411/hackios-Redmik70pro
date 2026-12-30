    // One private linear RGBA8 copy. The geometry, PTE access and both GPU
    // windows are kernel constants. No command words are taken from the client.
    if(c16_warm==6 && z11_branch){
        if(!src || !c53_ready(a) || z11_fence || c53_result[4])return false;
        c13_sync(src);
        for(unsigned y=0;y<32;y++)for(unsigned j=0;j<4;j++)
            src[y*832+828+j]=0xa5cc0000u+4*y+j;
        c13_sync(src);
        uint32_t *p=ring+153;
        c6_direct(p,0,0);
        if(p[13]!=c28_reg(0x8c01,1) || p[16]!=0xf03080 || p[18]!=p[16] ||
           p[31]!=0x61049400 || p[32] || p[47]!=0x702c0001)return false;
        p[14]=0;
        p[16]=p[18]=0xf03000;
        p[31]=(uint32_t)Z18_COPY_DST;p[32]=Z18_COPY_DST>>32;p[34]=Z18_WIDTH/16;
        p[43]=0;p[45]=((Z18_HEIGHT-1)<<16)|(Z18_WIDTH-1);
        memmove(p+53,p+42,17*4);
        p[42]=c28_reg(0xb2c0,5);
        p[43]=0x500030;
        p[44]=Z18_WIDTH|(Z18_HEIGHT<<15);
        p[45]=(uint32_t)Z18_COPY_SRC;p[46]=Z18_COPY_SRC>>32;p[47]=(Z18_WIDTH*4)<<3;
        p[48]=c28_reg(0x8401,4);
        p[49]=0;p[50]=(Z18_WIDTH-1)<<8;p[51]=0;p[52]=(Z18_HEIGHT-1)<<8;
        ring[223]=c53_pkt(0x46,4);ring[224]=0x08000031;
        ring[225]=0x61048010;ring[226]=0;ring[227]=7;
        ring[228]=c53_pkt(0x10,148);
        memset(ring+229,0,148*4);
        uint64_t now18=c22_now();
        if(!c1_submit(a,377,5) || c53_result[4]!=7 || !c53_ready(a))return false;
        z11_fence=c53_result[4];
        hakios_say("manet-z18: blit=%ux%u ns=%llu stamp=%u\n",
            Z18_WIDTH,Z18_HEIGHT,(unsigned long long)(c22_now()-now18),z11_fence);
        pos=377;
    }else
