/* Private A750 blits. 828/1440 = 414/720, 1792/3200 = 14/25.
 * Source 1680 maps exactly to 3000. Exclude the two rows needing neighbours. */
enum { C29_N=8, C29_W=1440, C29_H=23 };
static struct c29_output {
    unsigned frame,sid,valid;
    uint32_t line[C29_H][C29_W];
} c29_out[C29_N];
const uint32_t *manet_line29(unsigned frame,unsigned sid,unsigned y);
const uint32_t *manet_line29(unsigned frame,unsigned sid,unsigned y)
{
    if(!frame || !sid || y<3001 || y>3023)return NULL;
    for(unsigned i=0;i<C29_N;i++){
        struct c29_output *o=&c29_out[i];
        if(__atomic_load_n(&o->frame,__ATOMIC_ACQUIRE)==frame && o->sid==sid &&
           (o->valid&(1u<<(y-3001))))return o->line[y-3001];
    }
    return NULL;
}
static uint32_t c29_mix(uint32_t a,uint32_t b,unsigned w)
{
    if(!w || a==b)return a;
    unsigned rb=(((a&0xff00ff)*(256-w)+(b&0xff00ff)*w)>>8)&0xff00ff;
    unsigned ga=(((a>>8)&0xff00ff)*(256-w)+((b>>8)&0xff00ff)*w)&0xff00ff00;
    return rb|ga;
}
static uint32_t c29_pattern(unsigned x,unsigned y)
{
    return 0xff000000u|((x%256)<<16)|(y*16<<8)|((x/23+y)&1?0xe0:0x20);
}
static void c29_cmd(uint32_t *p,unsigned j)
{
    c6_direct(p,0,0);
    p[16]=p[18]=0xf03000u;
    p[31]=0x6104a000u+114688*j;
    p[34]=46; /* 736 pixels */
    p[43]=0;p[45]=(24u<<16)|719;
    memmove(p+53,p+42,17*4);
    p[42]=c28_reg(0xb2c0,5);
    p[43]=0x510030;
    p[44]=828|(14<<15);p[45]=0x61082000;p[46]=0;p[47]=3328<<3;
    p[48]=c28_reg(0x8401,4);
    p[49]=(414*j)<<8;p[50]=(414*j+413)<<8;p[51]=0;p[52]=13<<8;
}
static bool c29_post(struct b5f_state *a,uint32_t *ring,unsigned from,unsigned pos,unsigned seq)
{
    volatile uint32_t *gx=x5_gx;
    if(!c53_ready(a)||pos>8187||gx[0x806]!=from||gx[0x807]!=from||c53_result[193]||c53_result[1]!=5)return false;
    ring[pos++]=c53_pkt(0x46,4);ring[pos++]=0x08000031;
    ring[pos++]=0x61048304;ring[pos++]=0;ring[pos++]=seq;
#ifndef B53_HOST
    FlushPoC_DcacheRegion((vm_offset_t)ring,32768);
#endif
    b53_fence(NULL);
    c53_put(gx+0x807,pos);
#ifdef B53_HOST
    c29_emulate(gx,c53_result,ring,from,pos,seq);
#endif
    for(unsigned n=0;n<2000;n++){
        b53_fence(NULL);
        if(!c53_ready(a))return false;
        if(c53_result[193]==seq && gx[0x806]==pos && gx[0x807]==pos){
            if(gx[0x201] || gx[GEN7_CP_HW_FAULT] || gx[GEN7_CP_INTERRUPT_STATUS] ||
               gx[GEN7_CP_PROTECT_STATUS] || c53_result[1]!=5)return false;
            c53_result[193]=0;b53_fence(NULL);
            return !c53_result[193];
        }
        if(n>=32)f5_wait();
    }
    return false;
}
static bool c29_run(struct b5f_state *a,uint32_t *ring,volatile uint32_t *src,volatile uint32_t **dst)
{
    unsigned pos=382,count=0;
    static unsigned map[1440],mix[828];
    for(int x=0;x<1440;x++){
        int at=((2*x+1)*828-1440)*128/1440;
        map[x]=at<0?0:at>827*256?827*256:at;
    }
    for(unsigned b=0;b<=C29_N;b++){
        if(b && !c24_take(a,9))break;
        unsigned frame=b?c24.frame:0,sid=b?c24.sid:0;
        if(b && (!frame || !sid || frame!=last27))return false;
        uint64_t start=c22_now();
        for(unsigned y=0;y<14;y++){
            for(unsigned x=0;x<828;x++)
                src[832*y+x]=b?c24.ref[y][x]:c29_pattern(x,y);
            for(unsigned x=828;x<832;x++)src[832*y+x]=0xa5cc0000u+4*y+x-828;
        }
        for(unsigned j=0;j<2;j++){
            for(unsigned i=0;i<26624;i++)dst[j][i]=0x29000000u+(b<<16)+i;
            c13_sync(dst[j]);
            c29_cmd(ring+pos+70*j,j);
        }
        c13_sync(src);
        uint64_t kick=c22_now();
        if(!c29_post(a,ring,pos,pos+140,0x2900+b))return false;
        pos+=145;
        uint64_t retired=c22_now();
        c13_sync(src);c13_sync(dst[0]);c13_sync(dst[1]);
        unsigned guard=0,bad=0,seam=0,valid=0,maxerr=0,varied=0;
        for(unsigned j=0;j<2;j++){
            for(unsigned y=0;y<25;y++)for(unsigned x=720;x<736;x++)
                guard+=dst[j][736*y+x]!=0x29000000u+(b<<16)+736*y+x;
            for(unsigned i=18400;i<28672;i++)
                guard+=dst[j][i]!=(i<26624?0x29000000u+(b<<16)+i:0xc1100000u+i);
        }
        for(unsigned i=26624;i<28672;i++)guard+=src[i]!=0xc1100000u+i;
        for(unsigned y=0;y<14;y++)for(unsigned x=0;x<832;x++)
            guard+=src[832*y+x]!=(x>=828?0xa5cc0000u+4*y+x-828:b?c24.ref[y][x]:c29_pattern(x,y));
        if(guard){hakios_say("manet-gpu: c29 guard_fail=%u\n",guard);return false;}
        for(unsigned y=1;y<=23;y++){
            unsigned at=((2*y+1)*14-25)*128/25,k=at>>8;
            for(unsigned x=0;x<828;x++)
                mix[x]=c29_mix(src[832*k+x],src[832*(k+1)+x],at&255);
            unsigned before=bad;
            for(unsigned x=0;x<1440;x++){
                unsigned u=map[x]>>8;
                uint32_t cpu=c29_mix(mix[u],mix[u+(u<827)],map[x]&255);
                uint32_t gpu=dst[x/720][736*y+x%720];
                varied+=cpu!=src[0];
                if(b)c29_out[b-1].line[y-1][x]=gpu;
                if(cpu==gpu)continue;
                bad++;seam+=x==719||x==720;
                for(unsigned c=0;c<32;c+=8){
                    unsigned l=(cpu>>c)&255,r=(gpu>>c)&255,e=l>r?l-r:r-l;
                    if(e>maxerr)maxerr=e;
                }
            }
            if(before==bad)valid|=1u<<(y-1);
        }
        if(b){
            struct c29_output *o=&c29_out[b-1];
            o->valid=valid;o->sid=sid;
            __atomic_store_n(&o->frame,frame,__ATOMIC_RELEASE);
            count++;
        }
        uint64_t end=c22_now();
        hakios_say("manet-gpu: c29 b=%u frame=%u sid=%u fence=%#x pos=%u guard=%u bad=%u seam=%u max=%u varied=%u mask=%#x\n",
            b,frame,sid,0x2900+b,pos,guard,bad,seam,maxerr,varied,valid);
        hakios_say("manet-gpu: c29 ns=%u stage=%llu gpu=%llu check=%llu age=%llu\n",b,
            (unsigned long long)(kick-start),(unsigned long long)(retired-kick),
            (unsigned long long)(end-retired),(unsigned long long)(b?end-c24.start:0));
        if(b)c24_release(9);
    }
    /* Consume only initialized NOPs to the end, then restore c14's exact head. */
    ring[pos]=c53_pkt(0x10,8191-pos);
    memset(ring+pos+1,0,(8191-pos)*4);
    ring[0]=c53_pkt(0x10,376);memset(ring+1,0,376*4);
    if(!c29_post(a,ring,pos,377,0x29ff))return false;
    hakios_say("manet-gpu: c29 done=%u restored=382\n",count);
    return true;
}
