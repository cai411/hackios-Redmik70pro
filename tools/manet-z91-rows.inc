/* c23_dst remains read-only while collecting the next layer. Row metadata
 * belongs to the prior completed draw, regardless of worker arrival order. */
struct c91_stat { unsigned skip,accepted,overlap,diff,exact,remap; };
static struct c91_stat c91_stats[5];
static unsigned c91_remap;
static int c91_intersects(const struct c40_vertex *v,unsigned n){
    if(!v || n<3 || n>64)return 0;
    float l=828,r=0,a=1792,b=0;
    for(unsigned j=0;j<n;j++){
        if(v[j].w!=1 || !(v[j].x>=-16384 && v[j].x<=16384 && v[j].y>=-16384 && v[j].y<=16384))return 0;
        if(v[j].x<l)l=v[j].x;
        if(v[j].x>r)r=v[j].x;
        if(v[j].y<a)a=v[j].y;
        if(v[j].y>b)b=v[j].y;
    }
    for(unsigned y=a>0?(unsigned)a:0;y<c90_last.height && y<b;y++){
        const struct c90_history *h=c90_history+y;
        if(h->draw!=c90_last.draw)continue;
        for(unsigned i=0;i<h->n;i++){
            struct c76_run q=h->r[i];
            if(q.x<r && q.x+q.n>l)return 1;
        }
    }
    return 0;
}
static void c90_start(struct c50_tag *t,unsigned p,unsigned now,int pair){
    c90_phase=c90_target(t)?p:0;
    c90_matched=c91_remap=c90_follow=0;
    if(!c90_phase)return;
    struct c90_stat *s=c90_stat+p;
    s->armed++;
    if(pair)s->pairs++;
    c90_follow=c90_recent(t,p,now);
}
static int c90_keep(uint32_t *to,const uint32_t *from,unsigned n){
    if(n>=32 && to[0]==from[0] && to[n-1]==from[n-1] && !memcmp(to,from,n*4))return 1;
    memcpy(to,from,n*4);return 0;
}
static void c90_pack(unsigned y,unsigned x,unsigned pos,const uint32_t *fg,const uint32_t *bg,unsigned n){
    struct c90_stat *s=c90_stat+c90_phase;
    C76_ADD(s->staged,n);
    if(c90_keep(c23_src+pos,fg,n))C76_ADD(s->front,n);
    const struct c90_history *h=c90_history+y;
    struct c91_stat *q=c91_stats+c90_phase;
    uint32_t *dst=c23_base+pos;
    if(!c90_follow || h->draw!=c90_last.draw){
        if(c90_keep(dst,bg,n))C76_ADD(s->back,n);
        return;
    }
    /* Previous output spans are disjoint but not necessarily ordered.
     * Partition the current span into matching intersections and gaps.
     * No sampler pointer escapes, and each destination is staged once. */
    unsigned cursor=x;
    while(cursor<x+n){
        unsigned lo=x+n,hi=x+n,old=0;
        for(unsigned i=0;i<h->n;i++){
            struct c76_run r=h->r[i];
            if(r.x+r.n<=cursor || r.x>=lo)continue;
            lo=r.x<cursor?cursor:r.x;hi=r.x+r.n<x+n?r.x+r.n:x+n;
            old=r.pos+lo-r.x;
        }
        if(lo>cursor && c90_keep(dst+(cursor-x),bg+(cursor-x),lo-cursor))C76_ADD(s->back,lo-cursor);
        if(hi>lo){
            unsigned o=lo-x,k=hi-lo;
            const uint32_t *input=bg+o;
            C76_ADD(q->overlap,k);
            if(!memcmp(input,c23_dst+old,4*k)){
                input=c23_dst+old;
                C76_ADD(q->exact,k);
                unsigned mix=c23_overlap(fg+o,input,k);
                C76_ADD(c90_matched,mix);
                if(old!=pos+o)C76_ADD(c91_remap,mix);
            }else C76_ADD(q->diff,k);
            if(c90_keep(dst+o,input,k))C76_ADD(s->back,k);
        }
        cursor=hi;
    }
}
static void c91_dump(void){
    for(unsigned p=2;p<=4;p++){
        struct c91_stat *s=c91_stats+p;
        say("manet-z91: p=%u skip=%u accepted=%u overlap=%u changed=%u exact=%u remap=%u\n",
            p*2,s->skip,s->accepted,s->overlap,s->diff,s->exact,s->remap);
    }
}
