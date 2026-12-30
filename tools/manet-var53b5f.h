/* One RAM boot only. The original firmware table pool stays pinned through
 * loader return even on successful quiescence. No GX or RPMh programming. */
struct b5f_state {
    struct b53_ro *p;
    struct b3_watch *w;
    volatile uint32_t *g,*s,*cb,*bus,*h;
    uint64_t root;
    unsigned phase,fw,hfi,ack,value,reset,drained,removed;
};
static __attribute__((noinline)) void f5_wr(volatile uint32_t *r,uint32_t v)
{
#ifdef B53_HOST
    f5_mock(r,v);
#else
    *r=v;
    __asm__ volatile("dsb sy" ::: "memory");
#endif
}
static __attribute__((noinline)) void f5_root(volatile uint32_t *r,uint64_t v)
{
#ifdef B53_HOST
    f5_mock_root(r,v);
#else
    *(volatile uint64_t *)r=v;
    __asm__ volatile("dsb sy" ::: "memory");
#endif
}
static void f5_wait(void)
{
#ifndef B53_HOST
    delay_for_interval(100,NSEC_PER_USEC);
#endif
}
static bool f5_poll(volatile uint32_t *r,uint32_t mask,uint32_t goal,unsigned limit)
{
    for(unsigned i=0;i<limit;i++){
        uint32_t v=manet_stream_read(r);
        if(v==0xffffffffu)return false;
        if((v&mask)==goal)return true;
        f5_wait();
    }
    return false;
}
static bool f5_clock(struct b5f_state *a)
{
    volatile const uint32_t *c=a->p->cc;
    return (c[0x905c/4]&1) && (c[0x9168/4]>>31) && !(c[0x9108/4]&3) &&
        c[0x931c/4]==0x303 && c[0x93f0/4]==0x505;
}
static bool f5_clean(struct b5f_state *a)
{
    return f5_clock(a) && !__atomic_load_n(&a->w->latched,__ATOMIC_ACQUIRE) &&
        !a->s[0x48/4] && !(a->cb[0x58/4]&~0x400u);
}
static bool f5_route(struct b5f_state *a,unsigned route)
{
    if(a->s[0]!=0x290406)return false;
    for(unsigned i=0;i<24;i++)
        if(manet_stream_read(a->s+0x800/4+i)!=(i==5?B3_MATCH:0) ||
           manet_stream_read(a->s+0xc00/4+i)!=(i==5?route:0x20000))return false;
    return true;
}
static bool f5_image(struct b5f_state *a,unsigned ctl)
{
    volatile uint32_t *c=a->cb;
    return a->s[0x1808/4]==1 && a->s[0x1008/4]==0x1f300 &&
        (c[4]&~0x60u)==0x38011 && c[12]==0x80803520 && c[0]==ctl &&
        b3_root((volatile const uint64_t *)(c+8))==a->root &&
        b3_root((volatile const uint64_t *)(c+10))==(2ULL<<48) &&
        c[14]==0xff44 && !c[15] && c[1]==0x32b;
}
static bool f5_sync(struct b5f_state *a)
{
    if(!f5_clean(a) || a->g[0x16000/4]!=1 || !f5_route(a,0x20000) || !f5_image(a,0))return false;
    f5_wr(a->cb+0x610/4,2);
    f5_wr(a->cb+0x7f0/4,0xffffffffu);
    return f5_poll(a->cb+0x7f4/4,1,0,500) && f5_clean(a);
}
static bool f5_active(struct b5f_state *a,unsigned reset)
{
    return f5_clean(a) && a->g[0x16000/4]==reset && a->s[0x814/4]==B3_MATCH &&
        a->s[0xc14/4]==2 && a->cb[0]==0x27;
}
static bool f5_stage(struct b5f_state *a)
{
    volatile uint32_t *g=a->g,*ram=g+0x5000/4;
    const uint32_t *fw=(const uint32_t *)manet_pool.mem[16];
    for(unsigned n=0;n<135;n++){
        unsigned k=b5d_index(n);
        if(!f5_active(a,1) || manet_stream_read(ram+k)!=b53_backup[k])return false;
        f5_wr(ram+k,fw[k]);
        if(manet_stream_read(ram+k)!=fw[k])return false;
    }
    for(unsigned k=0;k<8192;k++){
        bool hit=k<119 || (k>=8166 && k<8176) || (k>=8183 && k<8189);
        if(manet_stream_read(ram+k)!=(hit?fw[k]:b53_backup[k]))return false;
    }
    uint64_t tick=1;
#ifndef B53_HOST
    __asm__ volatile("isb; mrs %0, cntvct_el0":"=r"(tick));
#endif
    const unsigned off[]={0x36200,0x36204,0x163c4,0x163c0,0x16070,0x16004,0x16614,0x16610,
        0x26c44,0x160b4,0x16738,0x1673c,0x16734,0x1503c,0x15000,0x15004,0x1664c,0x26c18,0x16618};
    const uint32_t cfg[]={(uint32_t)tick,(uint32_t)(tick>>32),1,1,0,2,0x60020000,1,
        0x80c808a0,0x4052,0,0x07090100,0x6000200f,1,1,1,0xffffffff,0xffffffff,0};
    for(unsigned i=0;i<sizeof(off)/sizeof(*off);i++){
        if(!f5_active(a,1))return false;
        f5_wr(g+off[i]/4,cfg[i]);
    }
    return f5_active(a,1) && !g[0x16070/4] && !(g[0x16600/4]&1) &&
        !g[0x16618/4] && g[0x16614/4]==0x60020000 && g[0x16610/4]==1;
}
static bool f5_live(struct b5f_state *a)
{
    return f5_active(a,0) && (a->g[0x16070/4]&0xfff)==0x100 &&
        (a->g[0x16600/4]&1) && a->g[0x16618/4]==1;
}
static bool f5_query(struct b5f_state *a)
{
    volatile uint32_t *h=a->h,*tx=h+212,*rx=h+1236;
    if(!f5_live(a) || h[16] || h[17] || h[28] || h[29])return false;
    for(unsigned k=0;k<4;k++)if(tx[k] || rx[k])return false;
    tx[0]=0x10030c;tx[1]=125;tx[2]=0;tx[3]=0xfafafafa;
    b53_fence(NULL);
    if(!f5_live(a) || h[16] || h[17] || h[28] || h[29] ||
        tx[0]!=0x10030c || tx[1]!=125 || tx[2] || tx[3]!=0xfafafafa)return false;
    h[17]=4;
    b53_fence(NULL);
    if(!f5_live(a))return false;
    f5_wr(a->g+0x16650/4,1);
    for(unsigned i=0;i<5000;i++){
        if(!f5_live(a))return false;
        unsigned count=h[29];
        if(count){
            b53_fence(NULL);
            if(count!=4 || h[16]!=4 || h[17]!=4 || h[28] ||
               (rx[0]&0xfff00)!=0x10400 || rx[1]!=0x10030c || rx[3])return false;
            uint32_t value=rx[2];
            b53_fence(NULL);
            if(!f5_live(a) || h[29]!=4 || h[28] || (rx[0]&0xfff00)!=0x10400 ||
               rx[1]!=0x10030c || rx[2]!=value || rx[3])return false;
            h[28]=4;
            b53_fence(NULL);
            if(!f5_live(a))return false;
            a->value=value;
            return true;
        }
        f5_wait();
    }
    return false;
}
