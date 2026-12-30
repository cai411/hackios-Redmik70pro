/* CA22 uses only private copies across the async boundary. A draw never waits
 * for a fence. The CA texture and the destination are borrowed for one call. */
#include "manet-z22-geometry.h"
struct z22_stats {
    unsigned seen,wide,busy,layout,queued,ready,unmatched,stale,audit,bad,gpu,reuse,copy;
};
struct z22_example {
    unsigned n,stage,w,h,pitch,weight,dw;
    int x,dx,y,dy;
};
static struct z22_stats z22_groups[3];
static struct z22_example z22_examples[8];
static unsigned z22_count,z22_lock,z22_state,z22_sent,z22_ok,z22_failed,z22_stop;
static unsigned z22_verified,z22_uses,z22_peak,z22_last_seq,z22_output,z22_errno;
static uint64_t z22_next,z22_us,z22_staging;
static struct ca22_req z22_job;
static struct z22_key z22_cached;
static uint32_t *z22_src,*z22_dst;
static uint8_t z22_used[1792];
static void z22_init(void){
    if(!z22_src)z22_src=calloc(2*CA22_PIXELS,sizeof(uint32_t));
    if(z22_src)z22_dst=z22_src+CA22_PIXELS;
}
static void z22_perform(void *unused){
    struct ca22_req r=z22_job;
    uint64_t start=mach_absolute_time();
    int rc=ioctl(zd_fd,_IOWR('H',50,struct ca22_req),&r);
    if(rc)z22_errno=(unsigned)errno;
    z22_us+=micros(mach_absolute_time()-start);
    if(!rc && r.seq>z22_last_seq && r.seq<=CA22_LIMIT && r.fence==0x5300+r.seq &&
       !memcmp(&r,&z22_job,__builtin_offsetof(struct ca22_req,seq))){
        z22_last_seq=r.seq;z22_output+=CA22_WIDTH*r.rows;
        z22_ok++;
        ZB_SET(z22_state,2);
    }else{
        z22_failed++;
        ZB_SET(z22_state,3);
    }
}
static void z22_record(const struct z22_view *v,unsigned n,unsigned stage){
    if(z22_count>=8)return;
    struct z22_example e={n,stage,v->key.w,v->key.h,(unsigned)v->stride,v->key.weight,
                          v->dw,v->key.x,v->key.dx,v->y,v->dy};
    for(unsigned i=0;i<z22_count;i++){
        struct z22_example *p=z22_examples+i;
        if(p->stage==stage && p->n==n && p->w==e.w && p->h==e.h &&
           p->x==e.x && p->dx==e.dx && p->weight==e.weight && p->dy==e.dy)return;
    }
    z22_examples[z22_count++]=e;
}
static int z22_unchanged(const struct z22_view *v,unsigned row){
    const struct ca22_req *r=&z22_job;
    unsigned q=z22_axis(row,r->rows,r->y0,r->y1,r->height);
    unsigned a=(v->qy<q?v->qy:q)>>8,b=((v->qy>q?v->qy:q)+255)>>8;
    if(b>=r->height)return 0;
    for(unsigned i=a;i<=b;i++)
        if(memcmp(v->src+i*v->stride,z22_src+i*r->pitch,r->width*4))return 0;
    return 1;
}
static int z22_use(struct z22_stats *s,const struct z22_view *v,unsigned row,
                   zd_sampler_fn ref,const uint8_t *sd,uint32_t *dst,unsigned flags){
    const uint32_t *p=z22_dst+row*CA22_PITCH;
    if(z22_verified<4 || !(++z22_uses&63)){
        ref(sd,CA22_WIDTH,dst,flags);
        const uint8_t *a=(const uint8_t *)p,*b=(const uint8_t *)dst;
        unsigned peak=0;
        for(unsigned i=0;i<CA22_WIDTH*4;i++){
            unsigned d=a[i]>b[i]?a[i]-b[i]:b[i]-a[i];
            if(d>peak)peak=d;
        }
        if(peak>z22_peak)z22_peak=peak;
        s->audit++;z22_verified++;
        if(peak>2){s->bad++;z22_stop=1;}
        return 1;
    }
    memcpy(dst,p,CA22_WIDTH*4);
    if(z22_used[row])s->reuse++;
    else{
        z22_used[row]=1;
        if(v->key.dx==65536 && v->inv==1.f && (v->key.x&65535)==32768 && !(v->qy&255))
            s->copy++;
        else s->gpu++;
    }
    return 1;
}
static int z22_locked(struct z22_stats *s,zd_sampler_fn ref,const uint8_t *sd,
                      unsigned n,uint32_t *dst,unsigned flags){
    unsigned state=ZB_GET(z22_state);
    if(z22_stop || !z22_src || state==1){s->queued++;return 0;}
    struct z22_view v={0};
    int valid=z22_view_row(&v,sd,dst);
    if(!valid || n!=CA22_WIDTH){
        z22_record(&v,n,valid?1:2);s->layout++;return 0;
    }
    if(state==2 && !memcmp(&v.key,&z22_cached,sizeof(v.key))){
        int row=z22_line(&z22_job,v.qy);
        if(row>=0){
            if(z22_unchanged(&v,(unsigned)row)){
                s->ready++;
                return z22_use(s,&v,(unsigned)row,ref,sd,dst,flags);
            }
            s->stale++;
        }else s->unmatched++;
    }
    if(z22_sent>=CA22_LIMIT || z22_failed>=3 || ZB_GET(zf_deadline))return 0;
    uint64_t start=micros(mach_absolute_time());
    if(start<z22_next)return 0;
    z22_next=start+2000;
    struct ca22_req r={.input=(uintptr_t)z22_src,.output=(uintptr_t)z22_dst,.tag=z22_sent+1};
    if(!z22_plan(&v,&r) || !ca22_valid(&r)){z22_record(&v,n,3);return 0;}
    z22_record(&v,n,4);
    z22_next=start+30000;
    for(unsigned i=0;i<r.height;i++)
        memcpy(z22_src+i*r.pitch,v.src+i*v.stride,4*r.width);
    z22_cached=v.key;z22_job=r;
    memset(z22_used,0,sizeof(z22_used));
    z22_sent++;z22_verified=0;z22_uses=0;
    z22_staging+=micros(mach_absolute_time())-start;
    ZB_SET(z22_state,1);
    dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),NULL,z22_perform);
    return 0;
}
static int z22_project(unsigned g,zd_sampler_fn ref,const uint8_t *sd,unsigned n,
                       uint32_t *dst,unsigned flags){
    struct z22_stats *s=z22_groups+g;
    ZB_ADD(s->seen);
    if(n==CA22_WIDTH)ZB_ADD(s->wide);
    if(!zb_lock(&z22_lock)){ZB_ADD(s->busy);return 0;}
    int used=z22_locked(s,ref,sd,n,dst,flags);
    ZB_SET(z22_lock,0);
    return used;
}
static void z22_dump(void){
    if(!zb_lock(&z22_lock)){say("manet-ca22: busy\n");return;}
    if(ZB_GET(z22_state)==1){say("manet-ca22: pending\n");ZB_SET(z22_lock,0);return;}
    for(unsigned i=0;i<3;i++){
        struct z22_stats *s=z22_groups+i;
        say("manet-ca22: group=%u seen=%u wide=%u busy=%u invalid=%u waiting=%u ready=%u miss=%u stale=%u audit=%u bad=%u gpu=%u reuse=%u copy=%u\n",
            i,ZB_GET(s->seen),ZB_GET(s->wide),ZB_GET(s->busy),s->layout,s->queued,s->ready,
            s->unmatched,s->stale,s->audit,s->bad,s->gpu,s->reuse,s->copy);
    }
    for(unsigned i=0;i<z22_count;i++){
        struct z22_example *e=z22_examples+i;
        say("manet-ca22: shape=%u stage=%u n=%u w=%u h=%u pitch=%u x=%d dx=%d y=%d dy=%d W=%u dW=%u\n",
            i,e->stage,e->n,e->w,e->h,e->pitch,e->x,e->dx,e->y,e->dy,e->weight,e->dw);
    }
    say("manet-ca22: sent=%u done=%u failed=%u errno=%u seq=%u pixels=%u peak=%u stage_us=%llu io_us=%llu\n",
        z22_sent,z22_ok,z22_failed,z22_errno,z22_last_seq,z22_output,z22_peak,
        (unsigned long long)z22_staging,(unsigned long long)z22_us);
    ZB_SET(z22_lock,0);
}
