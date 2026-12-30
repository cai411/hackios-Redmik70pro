/* Inclusive endpoints, fixed 64x8 RGBA8. Keep one immutable CP copy per check. */
struct c10_rect {unsigned x,y,r,b,color;};
static struct c10_rect c10_rect_at(unsigned frame,unsigned j)
{
    static const struct c10_rect base[]={
        {0,0,63,7,0xff269126},{3,1,35,5,0xff54af54},
        {20,3,63,7,0xff398039},{63,0,63,0,0xff72e372}};
    if(frame<4)return base[frame];
    unsigned x=(frame*7)%44,y=frame%4;
    if(!j)return (struct c10_rect){0,0,63,7,0xff181818+frame*0x10101};
    if(j==1)return (struct c10_rect){x,y,x+19,y+3,0xff369ce4};
    return (struct c10_rect){x+6,y+2,x+13,y+4,0xffe47029};
}
static bool c10_run(struct b5f_state *a,uint32_t *ring,volatile uint32_t *s)
{
    volatile uint32_t *gx=x5_gx,*d=c53_result+384;
    if(!c53_ready(a) || gx[0x806]!=24 || gx[0x807]!=24 || gx[0x201] ||
        (gx[0x210]&0x80000000u) || c53_result[192])return false;
    for(unsigned i=256;i<1024;i++)if(c53_result[i])return false;
    if(!c9a_auth(a))return false;
    ring[24]=c53_pkt(0x66,1);ring[25]=0;
    if(!c1_submit(a,26,3))return false;
    ring[31]=c53_pkt(0x3d,3);ring[32]=0x61048300;ring[33]=0;ring[34]=0x750a0001;
    if(!c1_submit(a,35,4) || c53_result[192]!=0x750a0001)return false;
    memcpy(ring+40,c53_fill_words+2,113*4);
    if(!c1_submit(a,153,5))return false;
    unsigned pos=158;
    for(unsigned f=0;f<16;f++){
        unsigned n=f<4?1:3;
        if(pos+59*n+16>4096 || !c53_ready(a) || gx[0x201])return false;
        for(unsigned j=0;j<n;j++){
            struct c10_rect q=c10_rect_at(f,j);
            if(q.x>q.r || q.r>=64 || q.y>q.b || q.b>=8)return false;
            uint32_t *p=ring+pos;
            c6_direct(p,q.color&255,(q.color>>8)&255);
            if(p[31]!=0x61049400 || p[34]!=4 || p[42]!=0x48840501 ||
                p[43] || p[44]!=0x48840601 || p[45]!=0x7003f)return false;
            p[26]=(q.color>>16)&255;
            p[43]=q.x|(q.y<<16);p[45]=q.r|(q.b<<16);
            pos+=59;
        }
        if(!c1_submit(a,pos,6+2*f))return false;
        pos+=5;
        c6a_copy(ring+pos,0x61049400,0x61048600);
        if(!c1_submit(a,pos+6,7+2*f) || !c53_ready(a))return false;
        pos+=11;
        unsigned src=0,copy=0,extra=0,hash=2166136261u,bad=512,got=0,want=0;
        for(unsigned i=0;i<512;i++){
            unsigned x=i%64,y=i/64,color=0;
            for(unsigned k=f<4?0:f;k<=f;k++){
                for(unsigned j=0;j<(k<4?1u:3u);j++){
                    struct c10_rect q=c10_rect_at(k,j);
                    if(x>=q.x && x<=q.r && y>=q.y && y<=q.b)color=q.color;
                }
            }
            unsigned v=s[256+i],w=d[i];
            src+=v==color;copy+=w==color;
            hash=(hash^w)*16777619u;
            if(bad==512 && (v!=color || w!=color)){bad=i;got=v!=color?v:w;want=color;}
        }
        for(unsigned i=0;i<256;i++)extra+=(s[i]!=(i?0:0xa7500001u))+(s[768+i]!=0);
        for(unsigned i=0;i<128;i++)extra+=(c53_result[256+i]!=0)+(d[512+i]!=0);
        hakios_say("manet-gpu: c10 frame=%u rects=%u src=%u copy=%u extra=%u hash=%#x irq=%#x\n",
            f,n,src,copy,extra,hash,gx[0x201]);
        if(bad!=512 || extra || gx[0x201]){
            hakios_say("manet-gpu: c10 bad=%u got=%#x want=%#x\n",bad,got,want);
            return false;
        }
    }
    return true;
}
