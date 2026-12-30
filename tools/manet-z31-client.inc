#include "manet-z31-abi.h"
static unsigned c31_queries,c31_fail,c31_source,c31_background,c31_dest,c31_write;
static unsigned c31_full,c31_bound,c31_multi,c31_same,c31_samples,c31_sampleout;
static unsigned c31_log_gate,c31_sid,c31_serial,c31_first,c31_y,c31_x,c31_width,c31_height;
static _Thread_local unsigned c31_tick,c31_sample_tick;
static int c31_valid(const struct ca31_view *v){return v->sid && v->sid!=~0u;}
static int c31_lookup(struct ca31_req *r){
    if(ZB_GET(c31_queries)>=8192 || ZB_ADD(c31_queries)>8192)return 0;
    if(ioctl(zd_fd,_IOWR('H',52,struct ca31_req),r)){ZB_ADD(c31_fail);return 0;}
    return 1;
}
static void c31_sample(const uint8_t *info,const uint32_t *d,unsigned n){
    if((c31_sample_tick++&511) || !info || !n || n>828)return;
    struct ca31_req r={.ptr={0,0,(uintptr_t)d},.n=n};
    memcpy(r.ptr,info,8);
    if(!c31_lookup(&r))return;
    if(c31_valid(r.view))ZB_ADD(c31_samples);
    if(c31_valid(r.view+2))ZB_ADD(c31_sampleout);
}
static unsigned c31_bind(struct c24_row *f,const uint32_t *bg,uint32_t *dst,unsigned n){
    if(!f && (c31_tick++&2047))return 0;
    struct ca31_req r={.ptr={f?f->src:0,(uintptr_t)bg,(uintptr_t)dst},.n=n};
    if(!c31_lookup(&r))return 0;
    const struct ca31_view *s=r.view,*b=s+1,*d=b+1;
    if(c31_valid(s))ZB_ADD(c31_source);
    if(c31_valid(b))ZB_ADD(c31_background);
    if(!c31_valid(d))return 0;
    ZB_ADD(c31_dest);
    if(d->writers==1)ZB_ADD(c31_write);
    if(d->w==828 && d->h==1792)ZB_ADD(c31_full);
    if(!c31_valid(b) || d->sid!=b->sid || d->serial!=b->serial ||
       d->x!=b->x || d->y!=b->y)return 0;
    ZB_ADD(c31_same);
    if(!f || !c31_valid(s) || s->sid==d->sid || s->writers || d->writers!=1 ||
       s->x || s->y || s->w!=f->w || s->h!=f->h || s->pitch!=f->stride || f->depth!=1)return 0;
    ZB_ADD(c31_bound);
    if(zb_lock(&c31_log_gate)){
        if(c31_sid==d->sid && c31_serial==d->serial){
            if(c31_first!=s->sid)ZB_ADD(c31_multi);
        }else{
            c31_sid=d->sid;c31_serial=d->serial;c31_first=s->sid;
            c31_x=d->x;c31_y=d->y;c31_width=d->w;c31_height=d->h;
        }
        ZB_SET(c31_log_gate,0);
    }
    return d->serial;
}
static void c31_dump(void){
    say("manet-z31: query=%u fail=%u sample=%u sampleDst=%u source=%u background=%u target=%u write=%u full=%u same=%u bound=%u multi=%u\n",
        ZB_GET(c31_queries),ZB_GET(c31_fail),ZB_GET(c31_samples),ZB_GET(c31_sampleout),
        ZB_GET(c31_source),ZB_GET(c31_background),ZB_GET(c31_dest),ZB_GET(c31_write),
        ZB_GET(c31_full),ZB_GET(c31_same),ZB_GET(c31_bound),ZB_GET(c31_multi));
    if(zb_lock(&c31_log_gate)){
        say("manet-z31: sid=%u serial=%u first=%u x=%u y=%u width=%u height=%u\n",
            c31_sid,c31_serial,c31_first,c31_x,c31_y,c31_width,c31_height);
        ZB_SET(c31_log_gate,0);
    }
}
