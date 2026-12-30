/* Per-polygon, post-sampling coverage. The underlying c75 row contains
 * disjoint intervals only. The top two bits of mixed encode the input kind.
 * Copy spans are already visible in the target and need no CPU replay.
 * For separate outputs keep a snapshot of the old destination, independent
 * of the two live inputs. Never retain a pointer to sampler scratch. */
enum {C88_COPY=0x8000,C88_OUT=0x4000,C88_COUNT=0x3fff};
struct c88_stat {
    unsigned armed,nearest,sampled,copy,copy_full,blend,out,other,alias,limit;
    unsigned held,external,committed,forwarded;
    unsigned bypass,changed;
};
static struct c88_stat c88_stat[5];
static uint32_t *c88_old;
/* Sparse probes cannot supply coverage. Count a changed desktop even
 * when the native renderer has skipped both instrumented entry points. */
static uint32_t c88_before[112*8];
static void c88_probe(const uint32_t *base,unsigned after){
    unsigned changed=0;
    for(unsigned y=0;y<112;y++)for(unsigned x=0;x<8;x++){
        unsigned i=y*8+x;
        uint32_t v=base[(y*16+8)*832+x*103+51];
        if(!after)c88_before[i]=v;
        else changed+=v!=c88_before[i];
    }
    if(after){
        c88_stat[c87_phase].bypass++;
        c88_stat[c87_phase].changed+=changed;
    }
}
static int c88_target(const struct c50_tag *t,const void *d,unsigned long n){
    uintptr_t off=(uintptr_t)d-t->base;
    return n && n<=828 && d && t->base && !(off&3) && off<3328*1792 && off%3328+n*4<=3312;
}
static int c88_external(uintptr_t base,const uint32_t *ptr,unsigned long n){
    uintptr_t p=(uintptr_t)ptr;
    return ptr && !(p&3) && p+4*n>=p && (p+4*n<=base || p>=base+3328*1792);
}
static const uint32_t *c88_saved(unsigned kind,unsigned pos){
    if(kind&C88_COPY)return c23_src+pos;
    return ((kind&C88_OUT)?c88_old:c23_base)+pos;
}
static int c88_same(const uint32_t *base,unsigned y){
    const struct c75_row *row=c75_rows+y;
    for(unsigned j=0;j<row->count;j++){
        struct c75_run r=row->run[j];
        unsigned pos=832*y+r.x;
        if(memcmp(base+pos,c88_saved(r.mixed,pos),4*r.n))return 0;
    }
    return 1;
}
static void c88_replay_except(struct c75_row *row,uint32_t *base,unsigned y,unsigned lo,unsigned hi){
    for(unsigned j=0;j<row->count;j++){
        struct c75_run r=row->run[j];
        if(r.mixed&C88_COPY)continue;
        for(unsigned side=0;side<2;side++){
            unsigned a=r.x,b=a+r.n;
            if(!side && b>lo)b=lo;
            if(side && a<hi)a=hi;
            if(a>=b)continue;
            unsigned pos=y*832+a;
            if(memcmp(base+pos,c88_saved(r.mixed,pos),4*(b-a))){ZB_ADD(c87_invalid);continue;}
            zf_over((const void *)(c23_src+pos),(const void *)(c23_base+pos),(void *)(base+pos),b-a);
            C76_ADD(c87_cpu,b-a);
        }
    }
    row->count=0;
}
static void c87_replay(struct c75_row *row,uint32_t *base,unsigned y){
    c88_replay_except(row,base,y,0,0);
}
/* Only a direct, completed write to the identified desktop allocation
 * counts. A sampler writing a temporary texture is diagnostic only. */
static int c88_store(uint32_t *dst,const uint32_t *bg,const uint32_t *fg,
                     unsigned long n,unsigned copy){
    const struct c50_tag *t=&c50_current;
    if(!t->desktop || !t->polygon || !n || n>828 || !dst)return 0;
    unsigned p=ZB_GET(c76_held);
    int active=t->polygon==ZB_GET(c87_owner);
    if(active)p=c87_phase;
    if(p<2 || p>4)return 0;
    struct c88_stat *s=c88_stat+p;
    if(!c88_target(t,dst,n)){C76_ADD(s->other,n);return 0;}
    if(copy==1)C76_ADD(s->nearest,n);
    else if(copy)C76_ADD(s->sampled,n);
    else if(dst==bg)C76_ADD(s->blend,n);
    else C76_ADD(s->out,n);
    if(!active)return 0;
    uintptr_t off=(uintptr_t)dst-t->base;
    unsigned x=off%3328/4,y=off/3328,pos=y*832+x;
    struct c75_row *row=c75_rows+y;
    if(!zb_lock(&row->lock)){ZB_ADD(c87_misses);return 0;}
    int used=0;
    for(unsigned j=0;j<row->count;j++){
        struct c75_run r=row->run[j];
        if(x<r.x+r.n && x+n>r.x){
            /* Do not consume a row twice, even if the next sampler uses
             * identical bytes. Preserve completed copy writes on fallback. */
            c88_replay_except(row,(uint32_t *)t->base,y,copy?x:0,copy?x+n:0);
            goto done;
        }
    }
    if(row->count>=8){ZB_ADD(s->limit);goto done;}
    unsigned kind=0;
    if(copy){
        memcpy(c23_src+pos,dst,n*4);
        kind=C88_COPY;
        C76_ADD(s->copy,n);
    }else{
        if(!fg || !bg || (fg!=dst && !c88_external(t->base,fg,n)) ||
           (bg!=dst && (!c88_old || !c88_external(t->base,bg,n))) ||
           (fg==dst && bg==dst)){ZB_ADD(s->alias);goto done;}
        if(dst!=bg){
            memcpy(c88_old+pos,dst,n*4);
            kind=C88_OUT;C76_ADD(s->external,n);
        }
        memcpy(c23_src+pos,fg,n*4);
        memcpy(c23_base+pos,bg,n*4);
        kind|=c23_overlap(c23_src+pos,c23_base+pos,n);
        C76_ADD(s->held,n);
    }
    row->run[row->count++]=(struct c75_run){x,n,kind};
    used=1;
done:
    ZB_SET(row->lock,0);return used;
}
static void c88_copy(uint32_t *dst,unsigned n,unsigned kind){
    if(c50_current.desktop)c88_store(dst,NULL,NULL,n,kind);
}
static int c87_span(uint32_t *dst,const uint32_t *bg,const uint32_t *fg,unsigned long n){
    return c88_store(dst,bg,fg,n,0);
}
static void c88_dump(void){
    for(unsigned p=2;p<=4;p++){
        struct c88_stat *s=c88_stat+p;
        say("manet-z88a: p=%u armed=%u nearest=%u sampled=%u in=%u out=%u other=%u alias=%u limit=%u\n",
            p*2,s->armed,s->nearest,s->sampled,s->blend,s->out,s->other,s->alias,s->limit);
        say("manet-z88b: p=%u copy=%u full=%u held=%u external=%u blended=%u forwarded=%u\n",
            p*2,s->copy,s->copy_full,s->held,s->external,s->committed,s->forwarded);
        say("manet-z88c: p=%u empty=%u changed=%u\n",p*2,s->bypass,s->changed);
    }
}
