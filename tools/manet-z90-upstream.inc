/* 828-pixel intermediate, contiguous BGRA, not the 832-pixel scanout.
 * Only the owned CA23 staging buffers survive a draw. A token match can
 * change scheduling, never the answer. Recheck every input against live
 * bytes, even on consecutive draws sharing an address. */
struct c90_stat {
    unsigned targets,armed,pairs,jobs,ok,applied,mixed,staged,front,back;
    unsigned follow,linked,chain,peak,full,check,area,tail;
};
static struct c90_stat c90_stat[5];
struct c90_last {
    uintptr_t image;
    unsigned height,task,draw,phase,seq,when,swapped,depth;
};
static struct c90_last c90_last;
struct c90_history {
    unsigned draw,n;
    struct c76_run r[12];
};
static struct c90_history c90_history[C76_H];
static unsigned c90_phase,c90_follow,c90_swapped,c90_matched;

static int c90_target(const struct c50_tag *t){
    return !t->desktop && t->task && t->polygon && t->image && !(t->image&3) &&
        t->width==828 && t->pitch==3312 && t->height && t->height<=1792 &&
        t->image+3312*t->height>=t->image;
}
static int c90_recent(const struct c50_tag *t,unsigned p,unsigned now){
    return c90_target(t) && c90_last.phase==p && t->image==c90_last.image &&
        t->height==c90_last.height && t->task!=c90_last.task &&
        t->polygon>c90_last.draw && now-c90_last.when<12000 &&
        c90_last.seq==c23_seq && !c23_pending && !c23_count && !c74_saved;
}
static void c90_flip(void){
    uint32_t *tmp=c23_dst;c23_dst=c23_base;c23_base=tmp;
}
static void c90_start(struct c50_tag *t,unsigned p,unsigned now,int pair){
    c90_phase=c90_target(t)?p:0;c90_matched=0;c90_swapped=0;c90_follow=0;
    if(!c90_phase)return;
    struct c90_stat *s=c90_stat+p;
    s->armed++;
    if(pair)s->pairs++;
    if(!c90_recent(t,p,now))return;
    c90_follow=1;
    /* Present the previous output as the next background. Both handles
     * return to their registered order before releasing c23_gate. */
    if(!c90_last.swapped){c90_flip();c90_swapped=1;}
}
static int c90_keep(uint32_t *to,const uint32_t *from,unsigned n){
    if(n>=32 && to[0]==from[0] && to[n-1]==from[n-1] && !memcmp(to,from,n*4))return 1;
    memcpy(to,from,n*4);return 0;
}
static void c90_pack(unsigned y,unsigned x,unsigned pos,const uint32_t *fg,const uint32_t *bg,unsigned n){
    struct c90_stat *s=c90_stat+c90_phase;
    C76_ADD(s->staged,n);
    if(c90_keep(c23_src+pos,fg,n))C76_ADD(s->front,n);
    if(!c90_keep(c23_base+pos,bg,n))return;
    C76_ADD(s->back,n);
    const struct c90_history *h=c90_history+y;
    if(!c90_follow || h->draw!=c90_last.draw)return;
    for(unsigned i=0;i<h->n;i++){
        struct c76_run r=h->r[i];
        if(r.pos==pos && r.x==x && r.n==n){C76_ADD(c90_matched,n);break;}
    }
}
static void c90_record(unsigned y,struct c76_run r,unsigned draw){
    struct c90_history *h=c90_history+y;
    if(h->draw!=draw){h->draw=draw;h->n=0;}
    if(h->n<12)h->r[h->n++]=r;
}
static void c90_close(struct c50_tag t,unsigned used,unsigned mixed,unsigned ok){
    if(c90_phase){
        struct c90_stat *s=c90_stat+c90_phase;
        if(used && ok){
            s->ok++;s->applied+=used;s->mixed+=mixed;
            unsigned depth=1;
            if(c90_follow){
                s->follow++;
                if(c90_matched && used==c76_count){
                    depth=c90_last.depth+1;
                    s->linked+=c90_matched;s->chain++;
                }
            }
            if(depth>s->peak)s->peak=depth;
            c90_last=(struct c90_last){t.image,t.height,t.task,t.polygon,c90_phase,
                c23_seq,(unsigned)c23_time(),c90_swapped,depth};
        }else if(c76_count)c90_last.phase=0;
    }else if(c76_count)c90_last.phase=0;
    if(c90_swapped)c90_flip();
    c90_swapped=c90_follow=c90_phase=0;
}
static void c90_dump(void){
    for(unsigned p=2;p<=4;p++){
        struct c90_stat *s=c90_stat+p;
        say("manet-z90a: p=%u targets=%u armed=%u pairs=%u jobs=%u ok=%u applied=%u mixed=%u follow=%u linked=%u chain=%u peak=%u\n",
            p*2,s->targets,s->armed,s->pairs,s->jobs,s->ok,s->applied,s->mixed,s->follow,s->linked,s->chain,s->peak);
        say("manet-z90b: p=%u staged=%u front=%u back=%u full=%u checked=%u area=%u tail=%u\n",
            p*2,s->staged,s->front,s->back,s->full,s->check,s->area,s->tail);
    }
}
