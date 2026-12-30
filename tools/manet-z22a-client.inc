/* Slot access is try-only. One owner can submit a bounded stripe. All other
 * callers, including other rendering threads, continue using the native path. */
#include "manet-z22a-stripe.h"
struct za_stats {
    unsigned seen,pixels,busy,layout,closed,delayed,attempt,refused,queued,failed;
    unsigned audit,bad,first,copy,reuse,stale,miss,other,peak,reason[8];
    unsigned audit_px,first_px,copy_px,reuse_px,eligible,full,partial;
    unsigned long long stage_us,io_us;
};
struct za_shape {
    unsigned stage,n,pitch,qy;
    struct z22_key key;
    int y,dy;
    unsigned dw;
};
static struct za_stats za_groups[3];
static struct za_shape za_example[3][5];
static unsigned za_count[3],za_lock,za_state,za_sent,za_ok,za_failed,za_seq,za_errno;
static unsigned za_checks,za_uses,za_output,za_slow,za_worst;
static uint64_t za_next;
static uint8_t za_used[ZA_ROWS];
static uint32_t *za_src,*za_out;
static struct za_strip za_live;
static void z22_init(void){
    if(!za_src)za_src=calloc(CA22_PIXELS+CA22_PITCH*ZA_ROWS,sizeof(uint32_t));
    if(za_src)za_out=za_src+CA22_PIXELS;
}
static void za_record(unsigned g,const struct z22_view *v,unsigned n,unsigned stage){
    struct za_shape *q=za_example[g];
    unsigned count=za_count[g];
    if(count==5)return;
    unsigned same=0;
    for(unsigned i=0;i<count;i++){
        if(q[i].stage!=stage)continue;
        if(q[i].n==n && q[i].key.dx==v->key.dx && q[i].key.x==v->key.x &&
           q[i].key.weight==v->key.weight)return;
        if(++same>=2)return;
    }
    q[count]=(struct za_shape){stage,n,(unsigned)v->stride,v->qy,v->key,v->y,v->dy,v->dw};
    za_count[g]++;
}
static int za_consume(struct za_stats *s,const struct z22_view *v,unsigned row,
                    zd_sampler_fn ref,const uint8_t *sd,uint32_t *dst,unsigned flags){
    const uint32_t *p=za_out+row*CA22_PITCH+za_live.off;
    unsigned n=za_live.n;
    if(za_checks<4 || !(++za_uses&63)){
        ref(sd,n,dst,flags);
        const uint8_t *a=(const uint8_t *)p,*b=(const uint8_t *)dst;
        unsigned peak=0;
        for(unsigned i=0;i<n*4;i++){
            unsigned d=a[i]>b[i]?a[i]-b[i]:b[i]-a[i];
            if(d>peak)peak=d;
        }
        if(peak>s->peak)s->peak=peak;
        s->audit++;s->audit_px+=n;za_checks++;
        if(peak>2){s->bad++;za_state=3;}
        return 1;
    }
    memcpy(dst,p,n*4);
    if(za_used[row]){s->reuse++;s->reuse_px+=n;}
    else{
        za_used[row]=1;
        if(za_live.copy && !(v->qy&255)){s->copy++;s->copy_px+=n;}
        else{s->first++;s->first_px+=n;}
    }
    return 1;
}
static int za_run(unsigned g,zd_sampler_fn ref,const uint8_t *sd,unsigned n,
                  uint32_t *dst,unsigned flags){
    struct za_stats *s=za_groups+g;
    struct z22_view v={0};
    if(!z22_view_row(&v,sd,dst) || n>CA22_WIDTH){
        s->layout++;za_record(g,&v,n,10);return 0;
    }
    s->eligible+=n;
    if(za_state==2 && n==za_live.n && !memcmp(&v.key,&za_live.key,sizeof(v.key))){
        int row=za_line(&za_live,v.qy);
        if(row>=0){
            if(za_same(&za_live,&v,(unsigned)row,za_src))
                return za_consume(s,&v,(unsigned)row,ref,sd,dst,flags);
            s->stale++;
        }else s->miss++;
    }else s->other++;
    if(za_state==3 || !za_src || za_sent>=(g?CA22_LIMIT:16) || za_failed>=2 ||
       g==2 || ZB_GET(zf_deadline) || za_slow>=2){
        s->closed++;za_record(g,&v,n,11);return 0;
    }
    uint64_t start=micros(mach_absolute_time());
    if(start<za_next){s->delayed++;return 0;}
    za_next=start+4000;
    struct za_strip p={.io={.input=(uintptr_t)za_src,.output=(uintptr_t)za_out,.tag=za_sent+1}};
    s->attempt++;
    int reason=za_plan(&p,&v,n);
    if(reason){
        s->refused++;s->reason[reason]++;za_record(g,&v,n,(unsigned)reason);return 0;
    }
    za_record(g,&v,n,0);
    za_state=0;
    za_snapshot(&p,&v,za_src);
    za_next=start+(g?26000:50000);
    s->queued++;za_sent++;
    struct ca22_req r=p.io;
    uint64_t begin=micros(mach_absolute_time());
    s->stage_us+=begin-start;
    int rc=ioctl(zd_fd,_IOWR('H',50,struct ca22_req),&r);
    int err=rc?errno:0;
    uint64_t cost=micros(mach_absolute_time())-begin;
    s->io_us+=cost;
    if(cost>za_worst)za_worst=(unsigned)cost;
    if(cost>8000)za_slow++;
    if(rc || r.seq<=za_seq || r.seq>CA22_LIMIT || r.fence!=0x5300+r.seq ||
       memcmp(&r,&p.io,__builtin_offsetof(struct ca22_req,seq))){
        za_errno=(unsigned)err;za_failed++;s->failed++;return 0;
    }
    za_ok++;za_seq=r.seq;za_output+=r.rows*CA22_WIDTH;za_live=p;
    memset(za_used,0,sizeof(za_used));
    za_checks=0;za_uses=0;za_state=2;
    int row=za_line(&za_live,v.qy);
    if(row<0 || !za_same(&za_live,&v,(unsigned)row,za_src))return 0;
    return za_consume(s,&v,(unsigned)row,ref,sd,dst,flags);
}
static int z22_project(unsigned g,zd_sampler_fn ref,const uint8_t *sd,unsigned n,
                       uint32_t *dst,unsigned flags){
    struct za_stats *s=za_groups+g;
    ZB_ADD(s->seen);__atomic_fetch_add(&s->pixels,n,__ATOMIC_RELAXED);
    if(n==828)ZB_ADD(s->full);
    if(n==588)ZB_ADD(s->partial);
    if(!zb_lock(&za_lock)){ZB_ADD(s->busy);return 0;}
    int used=za_run(g,ref,sd,n,dst,flags);
    ZB_SET(za_lock,0);
    return used;
}
static void z22_dump(void){
    if(!zb_lock(&za_lock)){say("manet-ca22a: busy\n");return;}
    for(unsigned i=0;i<3;i++){
        struct za_stats *s=za_groups+i;
        say("manet-ca22a: g=%u seen=%u px=%u full=%u crop=%u busy=%u invalid=%u validpx=%u closed=%u delayed=%u attempt=%u refused=%u sent=%u failed=%u\n",
            i,ZB_GET(s->seen),ZB_GET(s->pixels),ZB_GET(s->full),ZB_GET(s->partial),ZB_GET(s->busy),
            s->layout,s->eligible,s->closed,s->delayed,s->attempt,s->refused,s->queued,s->failed);
        say("manet-ca22a: used=%u audit=%u bad=%u peak=%u first=%u copy=%u reuse=%u apx=%u fpx=%u cpx=%u rpx=%u stale=%u miss=%u other=%u\n",
            i,s->audit,s->bad,s->peak,s->first,s->copy,s->reuse,s->audit_px,s->first_px,s->copy_px,s->reuse_px,s->stale,s->miss,s->other);
        say("manet-ca22a: plan=%u width=%u origin=%u extent=%u coord=%u height=%u line=%u abi=%u stage=%llu io=%llu\n",
            i,s->reason[1],s->reason[2],s->reason[3],s->reason[4],s->reason[5],s->reason[6],s->reason[7],s->stage_us,s->io_us);
        for(unsigned j=0;j<za_count[i];j++){
            struct za_shape *e=&za_example[i][j];
            struct z22_key *k=&e->key;
            say("manet-ca22a: shape=%u id=%u stage=%u n=%u w=%u h=%u pitch=%u x=%d dx=%d y=%d dy=%d W=%u dW=%u q=%u lo=%u hi=%u\n",
                i,j,e->stage,e->n,k->w,k->h,e->pitch,k->x,k->dx,e->y,e->dy,k->weight,e->dw,e->qy,k->minx,k->maxx);
        }
    }
    say("manet-ca22a: sent=%u done=%u failed=%u errno=%u seq=%u pixels=%u slow=%u worst=%u\n",
        za_sent,za_ok,za_failed,za_errno,za_seq,za_output,za_slow,za_worst);
    ZB_SET(za_lock,0);
}
