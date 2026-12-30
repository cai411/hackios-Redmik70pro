/* Two one-shot slots. The producer never waits on GPU or stores a surface pointer.
 * 0 free, 1 filling, 2 captured, 3 presented, 4 verified. */
enum { C22_WORDS=16*832 };
struct c22_slot {
    unsigned state,frame,sid,stride;
    uint64_t capture;
    uint32_t ref[16][828];
};
static struct c22_slot c22[2];
static uint64_t c22_now(void)
{
#ifdef B53_HOST
    static uint64_t ticks;
    return ++ticks;
#else
    uint64_t tick;
    __asm__ volatile("isb; mrs %0, cntvct_el0":"=r"(tick)::"memory");
    return tick;
#endif
}
static unsigned c22_state(unsigned j)
{
    return __atomic_load_n(&c22[j].state,__ATOMIC_ACQUIRE);
}
void manet_c21_capture(unsigned,unsigned,const unsigned char *,unsigned);
void manet_c21_capture(unsigned frame,unsigned sid,const unsigned char *p,unsigned stride)
{
    if(!frame || !sid || !p || stride<3312 || stride%4)return;
    unsigned j=c22_state(0)==3,empty=0;
    if(j && frame!=c22[0].frame+1)return;
    struct c22_slot *s=&c22[j];
    if(!__atomic_compare_exchange_n(&s->state,&empty,1,false,__ATOMIC_ACQ_REL,__ATOMIC_RELAXED))return;
    uint64_t t=c22_now();
    for(unsigned y=0;y<16;y++)memcpy(s->ref[y],p+(uint64_t)y*stride,3312);
    s->capture=c22_now()-t;
    s->frame=frame;s->sid=sid;s->stride=stride;
    __atomic_store_n(&s->state,2,__ATOMIC_RELEASE);
}
static bool c22_present(unsigned frame,unsigned sid)
{
    unsigned j=c22_state(0)==3;
    struct c22_slot *s=&c22[j];
    unsigned ready=2;
    return c22_state(j)==2 && frame==s->frame && sid==s->sid &&
        __atomic_compare_exchange_n(&s->state,&ready,3,false,__ATOMIC_ACQ_REL,__ATOMIC_RELAXED) && j;
}
static unsigned c22_word(unsigned i)
{
    unsigned x=i%832,y=i/832;
    return x<828?c22[y/16].ref[y%16][x]:0xa5cc0000u+4*y+x-828;
}
static bool c22_copy(struct b5f_state *a,uint32_t *ring,volatile uint32_t *src,volatile uint32_t *dst)
{
    volatile uint32_t *out[2]={dst,(volatile uint32_t *)c11_va[1]};
    volatile uint32_t *gx=x5_gx;
    if(c22_state(0)!=3 || c22_state(1)!=3 || !src || !dst || !out[1] ||
       src==dst || src==out[1] || dst==out[1] || c53_result[194])return false;
    uint64_t begin=c22_now();
    c13_sync(src);
    unsigned changed=0;
    for(unsigned j=0;j<2;j++){
        c13_sync(out[j]);
        for(unsigned i=0;i<C22_WORDS;i++){
            unsigned n=j*C22_WORDS+i,v=c22_word(n);
            if(j && i%832<828 && v!=c22_word(i))changed++;
            src[n]=v;out[j][i]=~v;
        }
        for(unsigned i=C22_WORDS;i<28672;i++)out[j][i]=0xc1100000u+i;
        c13_sync(out[j]);
    }
    c13_sync(src);
    for(unsigned i=0;i<26624;i++)
        if(src[i]!=c22_word(i) || out[i/C22_WORDS][i%C22_WORDS]!=~c22_word(i))return false;
    /* Two independently fenced batches in the existing 224+5 dwords.
     * NOP before both batches keeps the last fence at 382. */
    ring[153]=c53_pkt(0x10,122);
    memset(ring+154,0,122*4);
    unsigned pos=276;
    for(unsigned j=0;j<2;j++){
        for(unsigned k=0;k<8;k++){
            c6a_copy(ring+pos,0x61082000+6656*(8*j+k),0x6104a000+114688*j+6656*k);
            ring[pos+1]=1664;
            pos+=6;
        }
        ring[pos++]=c53_pkt(0x46,4);ring[pos++]=0x08000031;
        ring[pos++]=j?0x61048004:0x61048308;
        ring[pos++]=0;ring[pos++]=j?5:0x2201;
    }
    if(pos!=382 || !c53_ready(a) || gx[0x806]!=40 || gx[0x807]!=40 || c53_result[1]!=4)return false;
#ifndef B53_HOST
    FlushPoC_DcacheRegion((vm_offset_t)ring,32768);
#endif
    b53_fence(NULL);
    if(!c53_ready(a))return false;
    uint64_t kick=c22_now();
    c53_put(gx+0x807,329);
    unsigned pending=c53_result[194]==0;
    c53_put(gx+0x807,382);
    uint64_t posted=c22_now(),one=0,two=0;
#ifndef B53_HOST
    for(unsigned n=0;n<100000;n++){
        b53_fence(NULL);
        if(!one && c53_result[194]==0x2201)one=c22_now();
        if(one && c53_result[1]==5){two=c22_now();break;}
        if(!(n&255) && !c53_ready(a))return false;
    }
#else
    one=c22_now();two=c22_now();
#endif
    if(!c13_wait(a,pos,5,NULL) || c53_result[194]!=0x2201 || !one || !two)return false;
    uint64_t check=c22_now();
    c13_sync(src);
    unsigned errors[2]={0,0},guards=0,pad=0;
    for(unsigned j=0;j<2;j++){
        c13_sync(out[j]);
        for(unsigned i=0;i<C22_WORDS;i++){
            unsigned n=j*C22_WORDS+i,v=c22_word(n);
            if(src[n]!=v || out[j][i]!=v){
                if(i%832>=828)pad++;
                else errors[j]++;
            }
        }
        for(unsigned i=C22_WORDS;i<28672;i++)guards+=out[j][i]!=0xc1100000u+i;
    }
    for(unsigned i=26624;i<28672;i++)guards+=src[i]!=0xc1100000u+i;
    uint64_t end=c22_now();
    for(unsigned j=0;j<2;j++){
        struct c22_slot *s=&c22[j];
        hakios_say("manet-gpu: c22 slot=%u shown=%u sid=%u stride=%u y=880 pixels=13248 capture=%llu errors=%u\n",
            j,s->frame,s->sid,s->stride,(unsigned long long)s->capture,errors[j]);
        memset(s->ref,0,sizeof(s->ref));
    }
    hakios_say("manet-gpu: c22 packets=8+8 marks=0x2201/5 pending=%u changed=%u pad=%u guards=%u\n",
        pending,changed,pad,guards);
    hakios_say("manet-gpu: c22 hz=19200000 stage=%llu post=%llu first=%llu both=%llu verify=%llu\n",
        (unsigned long long)(kick-begin),(unsigned long long)(posted-kick),
        (unsigned long long)(one-kick),(unsigned long long)(two-kick),(unsigned long long)(end-check));
    if(errors[0] || errors[1] || pad || guards || !c53_ready(a))return false;
    for(unsigned j=0;j<2;j++)__atomic_store_n(&c22[j].state,4,__ATOMIC_RELEASE);
    return true;
}
