/* Production source-over paths. An image job comes from three explicit
 * vImage descriptors. CA scanlines without an image descriptor are always
 * counted as spans, even when several are packed into an A2D rectangle. */
#include "manet-z23-abi.h"
enum { C23_CAP=CA23_PITCH*CA23_HEIGHT,C23_N=256,C23_ROWS=128,C23_SETS=2048 };
struct c23_group { unsigned sources,pairs,queued,first,reuse,direct,full; };
static struct c23_group c23_groups[3];
static unsigned c23_sent,c23_ok,c23_failed,c23_seq,c23_pixels,c23_audit,c23_bad,c23_worst;
static unsigned c23_gate,c23_pending,c23_ready,c23_count,c23_rows,c23_images,c23_batch_group;
static unsigned c23_active,c23_wide,c23_closed,c23_slow,c23_direct_sent;
static uint64_t c23_next;
static uint32_t *c23_src,*c23_base,*c23_dst;
static struct ca23_req c23_request,c23_answer;
static unsigned c23_rc,c23_elapsed;
struct c23_cached {
    unsigned lock,key,used;
    uint32_t fg[C23_N],bg[C23_N],out[C23_N];
};
static struct c23_cached *c23_cache;
static void c23_init(void){
    if(c23_src)return;
    c23_src=calloc(3*C23_CAP,sizeof(uint32_t));
    if(!c23_src)return;
    c23_base=c23_src+C23_CAP;c23_dst=c23_base+C23_CAP;
    c23_cache=calloc(C23_SETS,sizeof(*c23_cache));
    ZB_SET(c23_active,1);
}
static uint64_t c23_time(void){return micros(mach_absolute_time());}
static int c23_window(void){
    return ZB_GET(c23_active) && ZB_GET(zb_active) && !ZB_GET(zf_deadline) &&
           !ZB_GET(c23_closed) && !ZB_GET(zb_bad);
}
static unsigned c23_overlap(const uint32_t *f,const uint32_t *b,unsigned n){
    unsigned count=0;
    for(unsigned x=0;x<n;x++){
        uint32_t a=f[x]>>24;
        count+=a && a!=255 && (b[x]>>24);
    }
    return count;
}
static int c23_begin(unsigned group,unsigned w,unsigned h){
    if(!c23_window() || c23_sent>=CA23_LIMIT || c23_failed>=2 || c23_slow>=2)return 0;
    c23_request=(struct ca23_req){(uintptr_t)c23_src,(uintptr_t)c23_base,(uintptr_t)c23_dst,
                                  w,h,(w+15)&~15u,c23_sent+1,0,0};
    if(!ca23_valid(&c23_request))return 0;
    c23_groups[group].queued++;
    c23_sent++;
    return 1;
}
static void c23_issue(void *unused){
    (void)unused;
    struct ca23_req r=c23_request;
    uint64_t start=c23_time();
    c23_rc=!c23_window() || ioctl(zd_fd,_IOWR('H',51,struct ca23_req),&r)!=0;
    c23_elapsed=(unsigned)(c23_time()-start);
    c23_answer=r;
    ZB_SET(c23_ready,1);
}
/* No data reaches a caller until the reply and all output bytes have been
 * checked. An exact per-pixel CPU audit is deliberately retained for bring-up. */
static int c23_accept(void){
    const struct ca23_req *r=&c23_answer;
    if(c23_elapsed>c23_worst)c23_worst=c23_elapsed;
    if(c23_elapsed>8000)c23_slow++;
    if(c23_rc || r->seq<=c23_seq || r->seq>CA23_LIMIT || r->fence!=0x5300u+r->seq ||
       memcmp(r,&c23_request,__builtin_offsetof(struct ca23_req,seq))){
        c23_failed++;return 0;
    }
    c23_ok++;c23_seq=r->seq;c23_pixels+=r->width*r->height;
    uint32_t reference[CA23_WIDTH];
    c23_audit++;
    for(unsigned y=0;y<r->height;y++){
        unsigned offset=y*r->pitch;
        zf_over((const uint8_t *)(c23_src+offset),(const uint8_t *)(c23_base+offset),
                (uint8_t *)reference,r->width);
        if(memcmp(reference,c23_dst+offset,4*r->width)){
            c23_bad++;ZB_SET(c23_closed,1);return 0;
        }
    }
    return 1;
}
static void c23_store(unsigned index){
    const uint32_t *f=c23_src+index*C23_N,*b=c23_base+index*C23_N;
    unsigned key=zb_key(f,b);
    struct c23_cached *slot=c23_cache+(key>>21);
    if(!zb_lock(&slot->lock))return;
    memcpy(slot->fg,f,C23_N*4);
    memcpy(slot->bg,b,C23_N*4);
    memcpy(slot->out,c23_dst+index*C23_N,C23_N*4);
    slot->used=0;
    ZB_SET(slot->key,key);ZB_SET(slot->lock,0);
}
static int c23_collect(void){
    if(!c23_pending)return 1;
    if(!ZB_GET(c23_ready))return 0;
    if(c23_accept()){
        for(unsigned i=0;i<c23_count;i++)c23_store(i);
        c23_rows+=c23_count;
    }
    c23_pending=0;c23_count=0;
    return 1;
}
/* Called after zb_blend has already validated the three 256-pixel spans.
 * No assumption is made about the bytes before or after each input. */
static int c23_span(const void *front,const void *back,void *output,unsigned key,unsigned ticket){
    unsigned group=ZB_GET(zc_group);
    if(!group || group>3 || !ZB_GET(c23_active) || !c23_cache || ZB_GET(c23_closed))return 0;
    struct c23_group *g=c23_groups+group-1;
    struct c23_cached *slot=c23_cache+(key>>21);
    if(ZB_GET(slot->key)==key && zb_lock(&slot->lock)){
        int hit=!memcmp(slot->fg,front,1024) && !memcmp(slot->bg,back,1024);
        if(hit){
            memcpy(output,slot->out,1024);
            __atomic_fetch_add(slot->used?&g->reuse:&g->first,256u,__ATOMIC_RELAXED);
            slot->used=1;
        }
        ZB_SET(slot->lock,0);
        if(hit)return 1;
    }
    if(group==3 || (ticket&3) || !c23_window() || !zb_lock(&c23_gate))return 0;
    if(!c23_collect() || !c23_window() || c23_sent>=(group==1?20:64) ||
       c23_count>=C23_ROWS || c23_time()<c23_next)goto done;
    if(!zf_candidate(front) || !c23_overlap(front,back,C23_N))goto done;
    if(!c23_count)c23_batch_group=group;
    if(c23_batch_group!=group){c23_count=0;c23_batch_group=group;}
    memcpy(c23_src+c23_count*C23_N,front,1024);
    memcpy(c23_base+c23_count*C23_N,back,1024);
    if(++c23_count==C23_ROWS){
        g->pairs++;g->sources+=2;
        if(c23_begin(group-1,C23_N,C23_ROWS)){
            ZB_SET(c23_ready,0);c23_pending=1;
            c23_next=c23_time()+(group==1?180000:55000);
            dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),NULL,c23_issue);
        }else c23_count=0;
    }
done:
    ZB_SET(c23_gate,0);return 0;
}
static int c23_image_valid(const zb_buf *q,unsigned w,unsigned h){
    if(!q || !q->data || ((uintptr_t)q->data&3) || q->width!=w || q->height!=h ||
       q->rowBytes<4*w || q->rowBytes>65536 || (q->rowBytes&3))return 0;
    uintptr_t end=(uintptr_t)q->data+(h-1)*q->rowBytes+w*4;
    return end>(uintptr_t)q->data;
}
static int c23_alias(const zb_buf *a,const zb_buf *o){
    uintptr_t x=(uintptr_t)a->data,y=(uintptr_t)o->data;
    if(x==y)return a->rowBytes!=o->rowBytes;
    return x<y?y-x<(a->height-1)*a->rowBytes+4*a->width:
               x-y<(o->height-1)*o->rowBytes+4*o->width;
}
static int c23_image(const zb_buf *a,const zb_buf *b,const zb_buf *o,uint32_t flags){
    unsigned group=ZB_GET(zc_group);
    if(!group || group>2 || !c23_window() || !a || a->height<2)return 0;
    ZB_ADD(c23_wide);
    if(flags!=16 && flags!=0)return 0;
    if(a->width>CA23_WIDTH || !a->width || a->height>CA23_HEIGHT ||
       a->width*a->height<512)return 0;
    unsigned w=(unsigned)a->width,h=(unsigned)a->height,pitch=(w+15)&~15u;
    if(!c23_image_valid(a,w,h) || !c23_image_valid(b,w,h) || !c23_image_valid(o,w,h) ||
       c23_alias(a,o) || c23_alias(b,o) || !zb_lock(&c23_gate))return 0;
    int used=0;
    if(!c23_collect() || !c23_window() || c23_direct_sent>=24 || c23_slow>=2)goto done;
    c23_count=0;
    unsigned overlap=0;
    for(unsigned y=0;y<h;y++){
        uint32_t *f=c23_src+y*pitch,*l=c23_base+y*pitch;
        memcpy(f,(uint8_t*)a->data+y*a->rowBytes,4*w);
        memcpy(l,(uint8_t*)b->data+y*b->rowBytes,4*w);
        memset(f+w,0,4*(pitch-w));memset(l+w,0,4*(pitch-w));
        if(!overlap)overlap=c23_overlap(f,l,w);
    }
    struct c23_group *g=c23_groups+group-1;
    g->sources+=2;
    if(!overlap)goto done;
    g->pairs++;
    if(!c23_begin(group-1,w,h))goto done;
    c23_direct_sent++;
    c23_issue(NULL);
    if(!c23_accept())goto done;
    /* Validate all source rows before the first write, including in-place
     * outputs. This callback never keeps a caller address after return. */
    for(unsigned y=0;y<h;y++)
        if(memcmp(c23_src+y*pitch,(uint8_t*)a->data+y*a->rowBytes,4*w) ||
           memcmp(c23_base+y*pitch,(uint8_t*)b->data+y*b->rowBytes,4*w))goto done;
    for(unsigned y=0;y<h;y++)memcpy((uint8_t*)o->data+y*o->rowBytes,c23_dst+y*pitch,4*w);
    g->direct+=w*h;g->full++;c23_images++;used=1;
done:
    ZB_SET(c23_gate,0);return used;
}
static ssize_t c23_vimage(const zb_buf *a,const zb_buf *b,const zb_buf *o,uint32_t flags){
    if(c23_image(a,b,o,flags))return 0;
    return ZB_ORIG(a,b,o,flags);
}
static void c23_dump(void){
    ZB_SET(c23_active,0);
    for(unsigned retry=0;!zb_lock(&c23_gate);retry++){
        if(retry>=40){say("manet-ca23: busy\n");return;}
        usleep(2000);
    }
    for(unsigned retry=0;!c23_collect();retry++){
        if(retry>=40){say("manet-ca23: unfinished\n");ZB_SET(c23_gate,0);return;}
        usleep(2000);
    }
    say("manet-ca23: sent=%u ok=%u failed=%u seq=%u pixels=%u audit=%u bad=%u worst=%u\n",
         c23_sent,c23_ok,c23_failed,c23_seq,c23_pixels,c23_audit,c23_bad,c23_worst);
    for(unsigned i=0;i<3;i++){
        struct c23_group *g=c23_groups+i;
        say("manet-ca23: g=%u sources=%u pairs=%u queued=%u first=%u reuse=%u direct=%u full=%u\n",
            i,g->sources,g->pairs,g->queued,ZB_GET(g->first),ZB_GET(g->reuse),g->direct,g->full);
    }
    say("manet-ca23: image_calls=%u image_jobs=%u image_used=%u packed_rows=%u\n",
        ZB_GET(c23_wide),c23_direct_sent,c23_images,c23_rows);
    ZB_SET(c23_gate,0);
}
