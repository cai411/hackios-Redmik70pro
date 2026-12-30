/* Evidence only. A page-aligned window always belongs entirely to the
 * current call. Never read a previous producer's pointer or use evidence
 * as pixels. Keep separate evidence for bound targets and actual writes. */
enum { C89_CPU=1,C89_GPU=2,C89_SAMPLE=3 };
struct c89_stat {
    unsigned bound,plain,screen,matched,prior,prior_gpu,saved,probe,hit,diff,expired;
    unsigned cpu,gpu,sample,busy,avoid,priority,scaled_skip;
    unsigned lock,from,to,draw,consumer,sid,serial,w,h,pitch,x,y,n,age,kind,offset;
};
static struct c89_stat c89_stats[5];
struct c89_record {
    uintptr_t key,image;
    unsigned lock,phase,task,draw,when,pitch,w,h,x,y,n,kind;
    uint32_t words[8];
};
static struct c89_record c89_pages[4096],c89_images[256];
static unsigned c89_index(uintptr_t key){
    return (unsigned)((key>>12)^(key>>24)^(key>>36))&4095;
}
static uintptr_t c89_key(const void *ptr,unsigned long n){
    uintptr_t a=(uintptr_t)ptr,k=(a+4095)&~(uintptr_t)4095;
    return a && !(a&3) && n>=8 && n<=828 && k>=a && (k-a)/4<=n-8?k:0;
}
static void c89_save(const struct c50_tag *t,const uint32_t *d,unsigned long n,unsigned kind){
    uintptr_t key=c89_key(d,n);
    if(!key || t->desktop || !t->task || !t->polygon || !t->image || !t->pitch)return;
    unsigned p=t->phase76;
    if(p<2 || p>4 || p!=ZB_GET(c76_held))return;
    uintptr_t off=(uintptr_t)d-t->image;
    if(off>=t->height*t->pitch || off%t->pitch+n*4>4*t->width || (off&3))return;
    struct c89_record *r=c89_pages+c89_index(key);
    struct c89_stat *s=c89_stats+p;
    if(!zb_lock(&r->lock)){ZB_ADD(s->busy);return;}
    r->key=key;r->image=t->image;r->phase=p;r->task=t->task;r->draw=t->polygon;
    r->pitch=t->pitch;r->w=t->width;r->h=t->height;
    r->x=off%t->pitch/4;r->y=off/t->pitch;r->n=n;r->kind=kind;r->when=(unsigned)c23_time();
    memcpy(r->words,(const void *)key,sizeof(r->words));
    ZB_SET(r->lock,0);ZB_ADD(s->saved);
}
static void c89_read(uintptr_t image,uintptr_t pitch,const uint32_t *src,const uint32_t *d,unsigned n){
    const struct c50_tag *t=&c50_current;
    uintptr_t key=c89_key(src,n);
    if(!key || !t->desktop || !t->base || !t->serial || !t->sid || !t->task || !t->polygon)return;
    unsigned p=ZB_GET(c76_held);
    if(p<2 || p>4)return;
    uintptr_t off=(uintptr_t)d-t->base;
    if(off>=3328*1792 || off%3328+n*4>3312 || (off&3))return;
    struct c89_stat *s=c89_stats+p;
    struct c89_record *r=c89_pages+c89_index(key);
    ZB_ADD(s->probe);
    if(!zb_lock(&r->lock)){ZB_ADD(s->busy);return;}
    if(r->key!=key || r->phase!=p)goto end;
    unsigned age=(unsigned)c23_time()-r->when;
    if(r->task==t->task || t->polygon<=r->draw || age>=100000){ZB_ADD(s->expired);goto end;}
    if(memcmp((const void *)key,r->words,sizeof(r->words))){ZB_ADD(s->diff);goto end;}
    ZB_ADD(s->hit);
    if(r->kind==C89_GPU)ZB_ADD(s->gpu);
    else if(r->kind==C89_SAMPLE)ZB_ADD(s->sample);
    else ZB_ADD(s->cpu);
    if(r->image==image && r->pitch==pitch)ZB_ADD(s->matched);
    if(zb_lock(&s->lock)){
        if(!s->from || (r->kind==C89_GPU && s->kind!=C89_GPU)){
            s->from=r->task;s->to=t->task;s->draw=r->draw;s->consumer=t->polygon;
            s->sid=t->sid;s->serial=t->serial;s->w=r->w;s->h=r->h;s->pitch=r->pitch;
            s->x=r->x;s->y=r->y;s->n=r->n;s->age=age;s->kind=r->kind;
            s->offset=(r->image==image && r->pitch==pitch);
        }
        ZB_SET(s->lock,0);
    }
end:
    ZB_SET(r->lock,0);
}
static struct c89_record *c89_image(uintptr_t base){
    return c89_images+((c89_index(base)^(base>>6))&255);
}
/* After the synchronous workers join, keep a numeric allocation token.
 * A previous target with the same address alone proves no pixel identity. */
static void c89_done(struct c50_tag t,unsigned gpu){
    unsigned p=t.phase76;
    if(p<2 || p>4 || t.desktop || !t.image || !t.pitch || !t.task || !t.polygon || t.width*t.height<8192)return;
    struct c89_record *r=c89_image(t.image);
    if(!zb_lock(&r->lock))return;
    r->key=t.image;r->phase=p;r->task=t.task;r->draw=t.polygon;
    r->pitch=t.pitch;r->w=t.width;r->h=t.height;r->when=(unsigned)c23_time();r->kind=gpu;
    ZB_SET(r->lock,0);ZB_ADD(c89_stats[p].bound);
}
static int c89_plain(struct c50_tag t,const uint8_t *state){
    unsigned p=ZB_GET(c76_held);
    if(!t.desktop || p<2 || p>4 || !c47_plain_draw(state))return 0;
    struct c89_stat *s=c89_stats+p;
    ZB_ADD(s->plain);
    uintptr_t image=c40_ptr(state+8),pitch=c40_ptr(state+24);
    unsigned w=c24_word(state+32),h=c24_word(state+36);
    if(w==828 && h==1792)ZB_ADD(s->screen);
    struct c89_record *r=c89_image(image);
    if(zb_lock(&r->lock)){
        if(image && r->key==image && r->phase==p && r->task!=t.task && t.polygon>r->draw &&
           (unsigned)c23_time()-r->when<100000 && r->pitch==pitch && r->w==w && r->h==h){
            ZB_ADD(s->prior);
            if(r->kind)ZB_ADD(s->prior_gpu);
        }
        ZB_SET(r->lock,0);
    }
    return 1;
}
static void c89_dump(void){
    for(unsigned p=2;p<=4;p++){
        struct c89_stat *s=c89_stats+p;
        say("manet-z89a: p=%u bound=%u plain=%u screen=%u prior=%u prior_gpu=%u avoid=%u priority=%u skip=%u\n",
            p*2,s->bound,s->plain,s->screen,s->prior,s->prior_gpu,s->avoid,s->priority,s->scaled_skip);
        say("manet-z89b: p=%u saved=%u probe=%u hit=%u matched=%u cpu=%u gpu=%u sample=%u diff=%u expired=%u busy=%u\n",
            p*2,s->saved,s->probe,s->hit,s->matched,s->cpu,s->gpu,s->sample,s->diff,s->expired,s->busy);
        say("manet-z89c: p=%u from=%u to=%u draw=%u consumer=%u sid=%u serial=%u w=%u h=%u pitch=%u x=%u y=%u n=%u age=%u kind=%u same=%u\n",
            p*2,s->from,s->to,s->draw,s->consumer,s->sid,s->serial,s->w,s->h,s->pitch,s->x,s->y,s->n,s->age,s->kind,s->offset);
    }
}
