/* Two 828-pixel rows with a 16-byte pad each. The first and second
 * 4K mappings of the surface are held until the terminal reboot. */
static bool c11_run(struct b5f_state *a,uint32_t *ring,volatile uint32_t *scratch)
{
    volatile uint32_t *gx=x5_gx,*src=c53_result+256,*dst=(volatile uint32_t *)c11_va;
    if(!dst || scratch!=c53_result+1024 || !c53_ready(a) || gx[0x806]!=24 ||
       gx[0x807]!=24 || gx[0x201] || (gx[0x210]&0x80000000u) || c53_result[192])return false;
    if(!c9a_auth(a))return false;
    ring[24]=c53_pkt(0x66,1);ring[25]=0;
    if(!c1_submit(a,26,3))return false;
    ring[31]=c53_pkt(0x3d,3);ring[32]=0x61048300;ring[33]=0;ring[34]=0x750b0001;
    if(!c1_submit(a,35,4) || c53_result[192]!=0x750b0001)return false;
    memcpy(ring+40,c53_fill_words+2,113*4);
    unsigned pos=153;
    for(unsigned y=0;y<2;y++){
        ring[pos++]=c53_pkt(0x3d,6);ring[pos++]=0x61048400+3328*y+3312;ring[pos++]=0;
        for(unsigned i=0;i<4;i++)ring[pos++]=0xa5cc0000+4*y+i;
    }
    if(!c1_submit(a,pos,5))return false;
    pos+=5;
    for(unsigned f=0;f<16;f++){
        unsigned x=(f*53+370)%760,hash=0;
        unsigned colors[]={0xff112030+f,0xffe44c27,0xff2873dc};
        if(pos+193>4096 || !c53_ready(a) || gx[0x201])return false;
        for(unsigned j=0;j<3;j++){
            uint32_t *p=ring+pos;
            unsigned c=colors[j];
            /* RGBA8 storage, explicit B,G,R,A byte order for BGRA surfaces. */
            c6_direct(p,c&255,(c>>8)&255);
            if(p[31]!=0x61049400 || p[34]!=4 || p[43] || p[45]!=0x7003f)return false;
            p[26]=(c>>16)&255;p[31]=0x61048400;p[34]=52;
            p[43]=j==0?0:j==1?x:0x10000+827;
            p[45]=0x10000+(j==1?x+63:827);
            pos+=59;
        }
        unsigned seq=7+2*f;
        if(!c1_submit(a,pos,seq-1))return false;
        pos+=5;
        if(manet_c11_read(c53_result+1,seq,&hash)!=2 || hash)return false;
        c6a_copy(ring+pos,0x61048400,0x6104a000);
        ring[pos+1]=1664;
        if(!c1_submit(a,pos+6,seq) || !c53_ready(a))return false;
        pos+=11;
        if(manet_c11_read(c53_result+1,seq,&hash)!=1)return false;
        unsigned match=0,copy=0,pad=0,extra=0,h=2166136261u;
        for(unsigned i=0;i<1664;i++){
            unsigned col=i%832,y=i/832;
            unsigned want=col>=828?0xa5cc0000+4*y+col-828:
                y && col==827?colors[2]:col>=x && col<x+64?colors[1]:colors[0];
            unsigned v=src[i],w=dst[i];
            if(col>=828)pad+=(v==want && w==want);
            else{match+=v==want;copy+=w==want;}
            h=(h^want)*16777619u;
        }
        for(unsigned i=1920;i<2048;i++)extra+=c53_result[i]!=0;
        for(unsigned i=1664;i<2048;i++)extra+=dst[i]!=0xc1100000u+i;
        hakios_say("manet-gpu: c11 frame=%u seq=%u src=%u copy=%u pad=%u extra=%u hash=%#x irq=%#x\n",
            f,seq,match,copy,pad,extra,hash,gx[0x201]);
        if(match!=1656 || copy!=1656 || pad!=8 || extra || h!=hash || gx[0x201]){
            hakios_say("manet-gpu: c11 first=%#x edge=%#x last=%#x expected=%#x\n",src[0],src[832],dst[1659],h);
            return false;
        }
    }
    return true;
}
