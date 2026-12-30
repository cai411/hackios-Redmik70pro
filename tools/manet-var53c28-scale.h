/* A750 linear RGBA8, fixed private surfaces only. Mesa freedreno
 * a6xx.xml A7XX TPL1 (pitch in bytes shifted by 3), tu_clear_blit.cc.
 * Three adjacent outputs: nearest, linear and premultiplied source-over. */
static uint32_t c28_reg(unsigned r,unsigned n)
{
    return 0x40000000u|(r<<8)|n|((1u^__builtin_parity(r))<<27)|((1u^__builtin_parity(n))<<7);
}
static unsigned c28_texel(unsigned x,unsigned y)
{
    return 0x80200000u | ((y*16)<<8) | ((x%32)*4);
}
static unsigned c28_ref(unsigned mode,unsigned x,unsigned y)
{
    if(mode!=1)return c28_texel(x/2,y/2)+(mode==2?0x7f102030u:0);
    unsigned u=x?2*x-1:0,v=y?2*y-1:0;
    if(u>252)u=252;
    if(v>28)v=28;
    unsigned a=(u/4)%32,b=(a+1)%32;
    return 0x80200000u | ((4*v)<<8) | (a*(4-u%4)+b*(u%4));
}
static bool c28_scale(struct b5f_state *a,uint32_t *ring,volatile uint32_t *src,volatile uint32_t *dst)
{
    if(!src || src==dst || !c53_ready(a))return false;
    c13_sync(src);c13_sync(dst);
    for(unsigned i=0;i<26624;i++){
        unsigned x=i%832,y=i/832;
        src[i]=x>=828?0xa5cc0000u+4*y+x-828:(x<64 && y<8?c28_texel(x,y):0x80123456u);
        dst[i]=0xff204060u;
    }
    c13_sync(src);c13_sync(dst);
    for(unsigned mode=0;mode<3;mode++){
        uint32_t *p=ring+153+70*mode;
        c6_direct(p,0,0);
        if(p[13]!=c28_reg(0x8c01,1) || p[16]!=0xf03080 || p[18]!=p[16] ||
           p[31]!=0x61049400 || p[47]!=0x702c0001)return false;
        p[14]=mode==2?(1u|(1u<<6)|(7u<<14)|(1u<<19)|(7u<<27)):0;
        p[16]=p[18]=0xf03000u;
        p[31]=0x6104a000;p[34]=52;
        p[43]=128*mode;p[45]=0xf0000+128*mode+127;
        memmove(p+53,p+42,17*4);
        p[42]=c28_reg(0xb2c0,5);
        p[43]=0x500030u|(mode==1?0x10000u:0);
        p[44]=64|(8<<15);p[45]=0x61082000;p[46]=0;p[47]=3328<<3;
        p[48]=c28_reg(0x8401,4);
        p[49]=0;p[50]=63<<8;p[51]=0;p[52]=7<<8;
    }
    ring[363]=c53_pkt(0x10,13);
    memset(ring+364,0,13*4);
    uint64_t t=c22_now();
    if(!c1_submit(a,377,5))return false;
    uint64_t elapsed=c22_now()-t;
    c13_sync(src);c13_sync(dst);
    unsigned bad[3]={0},guard=0,first[3]={0};
    for(unsigned i=0;i<28672;i++){
        unsigned x=i%832,y=i/832;
        unsigned expect=i>=26624?0xc1100000u+i:x>=828?0xa5cc0000u+4*y+x-828:
            x<64 && y<8?c28_texel(x,y):0x80123456u;
        guard+=src[i]!=expect;
        if(y<16 && x<384){
            unsigned mode=x/128;
            if(dst[i]!=c28_ref(mode,x%128,y)){
                if(!bad[mode])first[mode]=dst[i];
                bad[mode]++;
            }
        }else guard+=dst[i]!=(i>=26624?0xc1100000u+i:0xff204060u);
    }
    hakios_say("manet-gpu: c28 scale=2 nearest_bad=%u linear_bad=%u over_bad=%u guard=%u ns=%llu\n",
        bad[0],bad[1],bad[2],guard,(unsigned long long)elapsed);
    hakios_say("manet-gpu: c28 first=%#x/%#x/%#x\n",first[0],first[1],first[2]);
    /* Never publish probe pixels. The c14 run overwrites the active area. */
    return !guard && c53_ready(a);
}
