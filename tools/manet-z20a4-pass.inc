    if(c16_warm==7 && z11_branch){
        if(!src || !c53_ready(a) || z11_fence || c53_result[4])return false;
        // Preserve the input padding expected by the board self-test below.
        c13_sync(src);
        for(unsigned y=0;y<32;y++)for(unsigned j=0;j<4;j++)
            src[y*832+828+j]=0xa5cc0000u+4*y+j;
        c13_sync(src);
        unsigned n=z20_emit(ring+153,177,&z20_scene_active);
        if(!n || n>177)return false;
        unsigned at=153+n;
        ring[at++]=c53_pkt(0x46,4);ring[at++]=0x08000031;
        ring[at++]=0x61048010;ring[at++]=0;ring[at++]=8;
        ring[at]=c53_pkt(0x10,376-at);
        memset(ring+at+1,0,(376-at)*4);
        uint64_t begin20=c22_now();
        if(!c1_submit(a,377,5) || c53_result[4]!=8 || !c53_ready(a))return false;
        z11_fence=c53_result[4];
        hakios_say("manet-z20p: solids=%u ns=%llu stamp=%u\n",z20_scene_active.count,
            (unsigned long long)(c22_now()-begin20),z11_fence);
        pos=377;
    }else
