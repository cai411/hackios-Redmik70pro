/* Single-producer snapshot, published before the matching present callback.
 * No surface address or live display page is passed to the command processor. */
static unsigned c21_state,c21_frame,c21_sid,c21_stride;
static uint32_t c21_ref[32][828];
void manet_c21_capture(unsigned,unsigned,const unsigned char *,unsigned);
void manet_c21_capture(unsigned frame,unsigned sid,const unsigned char *p,unsigned stride)
{
    unsigned empty=0;
    if(!frame || !sid || !p || stride<3312 || stride%4 ||
       !__atomic_compare_exchange_n(&c21_state,&empty,1,false,__ATOMIC_ACQ_REL,__ATOMIC_RELAXED))return;
    for(unsigned y=0;y<32;y++)memcpy(c21_ref[y],p+(uint64_t)y*stride,3312);
    c21_frame=frame;c21_sid=sid;c21_stride=stride;
    __atomic_store_n(&c21_state,2,__ATOMIC_RELEASE);
}
static unsigned c21_word(unsigned i)
{
    unsigned x=i%832,y=i/832;
    return x<828?c21_ref[y][x]:0xa5cc0000u+4*y+x-828;
}
static bool c21_copy(struct b5f_state *a,uint32_t *ring,volatile uint32_t *src,volatile uint32_t *dst)
{
    if(__atomic_load_n(&c21_state,__ATOMIC_ACQUIRE)!=2 || !src || !dst || src==dst)return false;
    c13_sync(src);c13_sync(dst);
    unsigned varied=0;
    for(unsigned i=0;i<26624;i++){
        unsigned v=c21_word(i);
        if(i%832<828 && v!=c21_ref[0][0])varied=1;
        src[i]=v;dst[i]=~v;
    }
    c13_sync(src);c13_sync(dst);
    for(unsigned i=0;i<26624;i++)if(src[i]!=c21_word(i) || dst[i]!=~c21_word(i))return false;
    /* Reuse the 224 dwords of fence 5. Preserve all subsequent ring offsets. */
    for(unsigned j=0;j<16;j++){
        uint32_t *p=ring+153+6*j;
        c6a_copy(p,0x61082000+6656*j,0x6104a000+6656*j);
        p[1]=1664;
    }
    ring[249]=c53_pkt(0x10,127);
    memset(ring+250,0,127*4);
    if(!c1_submit(a,377,5))return false;
    c13_sync(src);c13_sync(dst);
    unsigned errors=0,guards=0,pad=0;
    for(unsigned i=0;i<28672;i++){
        unsigned v=i<26624?c21_word(i):0xc1100000u+i;
        if(src[i]!=v || dst[i]!=v){
            if(i>=26624)guards++;
            else if(i%832>=828)pad++;
            else errors++;
        }
    }
    hakios_say("manet-gpu: c21 shown=%u sid=%u stride=%u y=880 bgra=26496 varied=%u inverse=26624 packets=16 fence=5 errors=%u pad=%u guards=%u\n",
        c21_frame,c21_sid,c21_stride,varied,errors,pad,guards);
    memset(c21_ref,0,sizeof(c21_ref));
    __atomic_store_n(&c21_state,3,__ATOMIC_RELEASE);
    return !errors && !pad && !guards && c53_ready(a);
}
