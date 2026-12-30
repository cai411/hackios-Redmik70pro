#include "manet-z16d-row.h"
#include "manet-z16b-blend.h"
#include <sys/ioctl.h>
extern int zf_candidate(const uint8_t *);
extern void zf_over(const uint8_t *,const uint8_t *,uint8_t *,unsigned);
#define z16b_over zf_over
/* Match the packed vImage_Buffer ABI without importing unrelated SDK types. */
typedef struct { void *data; unsigned long height,width,rowBytes; } zb_buf;
extern ssize_t vImagePremultipliedAlphaBlend_BGRA8888(const zb_buf *,const zb_buf *,const zb_buf *,uint32_t);
#define ZB_ORIG vImagePremultipliedAlphaBlend_BGRA8888
#define ZB_GET(x) __atomic_load_n(&(x),__ATOMIC_ACQUIRE)
#define ZB_SET(x,v) __atomic_store_n(&(x),(v),__ATOMIC_RELEASE)
#define ZB_ADD(x) __atomic_fetch_add(&(x),1,__ATOMIC_RELAXED)
static unsigned zb_active,zb_accel,zb_attempts,zb_fast,zb_hits,zb_bad,zb_posted,zb_returned,zb_exact_user;
static unsigned zb_status,zb_error;
/* 0 idle, 1 copying, 2 one candidate, 3 sealed, 4 in flight, 5 closed. */
static struct zd_batch zb_capture;
static unsigned zd_ticket,zd_busy,zd_queued,zd_drained,zd_sent,zd_dropped,zd_paired,zd_linear;
static int zd_fd;
static unsigned ze_polls,ze_probes,ze_valid,ze_fail,ze_err,ze_first,ze_rxerr,ze_reads,ze_start_error;
static unsigned ze_last_seq;
/* Budget by gesture. A fast startup must not exhaust all 128 tags
 * before the down drag. Only the poller issues requests. */
static unsigned zf_limit=24,zf_other,zf_gap,zf_distinct,zf_timed,zf_same;
static unsigned zf_late,zf_wait,zf_poll_state[6];
static uint64_t zf_deadline,zf_last,zf_peak,zf_total,zf_age,zf_pair_age;
static void zf_window(unsigned downs,unsigned ups){
    unsigned limit=downs==1?24:downs==2?44:downs==3?64:ups==4?128:104;
    ZB_SET(zf_limit,limit);
    /* The kernel closes writes on the last UP, even while the release
     * animation is running. Retired packets are still readable. */
    if(ups==4)ZB_SET(zf_deadline,micros(mach_absolute_time()));
}
static uintptr_t zd_addr;
static pthread_t zd_owner;
static struct zd_job zd_jobs[ZD_LIMIT];
static struct zb_cache { unsigned lock,key; struct zb_row row; } zb_entries[128];
static unsigned zb_key(const void *a,const void *b){
    unsigned x,y,u,v;
    memcpy(&x,a,4); memcpy(&y,b,4);
    memcpy(&u,(const char *)a+508,4); memcpy(&v,(const char *)b+772,4);
    unsigned c,d;
    memcpy(&c,(const char *)a+1020,4);memcpy(&d,(const char *)b+1020,4);
    x=(x+u*131u)*2654435761u+(y+v*257u)*2246822519u+(c^d)*0x85ebca77u;
    return (x^(x>>16))|1;
}
static bool zb_lock(unsigned *v){
    unsigned empty=0;
    return __atomic_compare_exchange_n(v,&empty,1,0,__ATOMIC_ACQUIRE,__ATOMIC_RELAXED);
}
static bool zb_partial(const void *a,const void *b,unsigned n){
    uintptr_t x=(uintptr_t)a,y=(uintptr_t)b;
    return x!=y && (x>y?x-y:y-x)<n;
}
static bool zd_change(unsigned from,unsigned to){
    return __atomic_compare_exchange_n(&zb_status,&from,to,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
}
static inline void zd_split(void){
    if(ZB_GET(zb_status)==2) (void)zd_change(2,3);
}
/* Batch independent, distinct spans on one render thread. Short or opaque
 * calls may intervene, so these are never labelled adjacent screen lines.
 * The worker additionally intersects both timestamps with a real swap. */
static ssize_t zd_capture_row(const zb_buf *a,const zb_buf *b,const zb_buf *out,
                              uint32_t flags,unsigned ticket,unsigned index){
    struct zd_batch *q=&zb_capture;
    ZB_ADD(ze_probes);
    uint64_t at=mach_absolute_time();
    if(!index){
        q->tag=ZB_GET(zd_queued)+1;
        q->count=1;q->linear=0;
        q->first=q->last=at;
        zd_ticket=ticket;zd_addr=(uintptr_t)out->data;zd_owner=pthread_self();
    }
    struct zb_row *r=&q->rows[index];
    r->width=ZB_N;r->tag=q->tag;
    memcpy(r->top,a->data,1024);memcpy(r->bottom,b->data,1024);
    ssize_t rc=ZB_ORIG(a,b,out,flags);
    bool same=index && !memcmp(q->rows[0].top,r->top,1024) &&
                       !memcmp(q->rows[0].bottom,r->bottom,1024);
    if(same)ZB_ADD(zf_same);
    if(!rc && !same && zb_mixed(r)){
        ZB_ADD(ze_valid);
        memcpy(r->ref,out->data,1024);
        uint32_t trial[ZB_N];
        z16b_over((const void *)r->top,(const void *)r->bottom,(void *)trial,ZB_N);
        if(memcmp(trial,r->ref,1024)){ZB_ADD(zb_bad);ZB_SET(zb_accel,0);}
        if(index){
            q->last=at;q->count=2;
            q->linear=zd_ticket+1==ticket && (uintptr_t)out->data-zd_addr==1024;
            ZB_ADD(zf_distinct);
            if(zd_ticket+1!=ticket)ZB_ADD(zf_gap);
            uint64_t gap=micros(at-q->first);
            if(gap>ZB_GET(zf_pair_age))ZB_SET(zf_pair_age,gap);
        }
        ZB_SET(zb_status,index?3:2);
    }else ZB_SET(zb_status,index?2:0);
    return rc;
}
/* No waiting, IPC, or memory allocation on the normal render path. */
static ssize_t zb_blend(const zb_buf *a,const zb_buf *b,const zb_buf *out,uint32_t flags){
    if(!ZB_GET(zb_active) || flags!=16 || a->height!=1 || b->height!=1 || out->height!=1 ||
       a->width!=ZB_N || b->width!=ZB_N || out->width!=ZB_N ||
       a->rowBytes!=1024 || b->rowBytes!=1024 || out->rowBytes!=1024 ||
       !a->data || !b->data || !out->data ||
       zb_partial(a->data,out->data,1024) || zb_partial(b->data,out->data,1024))
        {zd_split();return ZB_ORIG(a,b,out,flags);}
    unsigned n=ZB_ADD(zb_attempts);
    unsigned key=zb_key(a->data,b->data);
    struct zb_cache *slot=&zb_entries[key>>25];
    if(ZB_GET(slot->key)==key && zb_lock(&slot->lock)){
        bool match=!memcmp(slot->row.top,a->data,1024) && !memcmp(slot->row.bottom,b->data,1024);
        if(match)memcpy(out->data,slot->row.ref,1024);
        ZB_SET(slot->lock,0);
        if(match){ZB_ADD(zb_hits);return 0;}
    }
    unsigned state=ZB_GET(zb_status);
    if(!state && n%31u==0 && !ZB_GET(zf_deadline) && ZB_GET(zd_queued)<ZB_GET(zf_limit) &&
       zf_candidate(a->data) && zd_change(0,1))
        return zd_capture_row(a,b,out,flags,n,0);
    if(state==2 && zd_change(2,1)){
        if(!pthread_equal(zd_owner,pthread_self())){
            ZB_ADD(zf_other);ZB_SET(zb_status,2);
        }else if(n-zd_ticket>384 || micros(mach_absolute_time()-zb_capture.first)>1000){
            ZB_ADD(zf_timed);ZB_SET(zb_status,3);
        }else if(zf_candidate(a->data)){
            return zd_capture_row(a,b,out,flags,n,1);
        }else ZB_SET(zb_status,2);
    }
    if(ZB_GET(zb_accel)){
        z16b_over(a->data,b->data,out->data,ZB_N);
        ZB_ADD(zb_fast);
        return 0;
    }
    return ZB_ORIG(a,b,out,flags);
}
/* A separate reader owns ioctl, validation, and cache publication until stop.
 * Never cache an unverified row, even if its partner passed pixel comparison. */
static void zd_receive(void){
    struct zd_reply reply;
    ze_reads++;
    if(ioctl(zd_fd,_IOR('H',45,struct zd_reply),&reply)){
        int e=errno;
        if(e!=EAGAIN && e!=EINTR)ze_rxerr=(unsigned)e;
        return;
    }
    const struct zd_job *j=&reply.job;
    const struct zd_batch *q=&zb_capture;
    unsigned count=j->count;
    bool valid=j->tag==q->tag && count<=q->count && !reply.mismatch &&
               j->linear==(count==2 && q->linear);
    if(!count && (j->src || j->sourceSid || j->seq || j->frame || j->sid || j->fence))valid=false;
    if(valid && count){
        valid=j->seq && j->seq<=900 && j->src && j->sourceSid && j->frame>=j->src &&
              j->sid && j->fence==0x3800+j->seq &&
              (j->src!=j->frame || j->sourceSid==j->sid) &&
              j->seq>ze_last_seq;
        for(unsigned i=0;valid && i<count;i++)
            valid=!memcmp(q->rows[i].ref,reply.pixels[i],1024);
    }
    if(!valid)ZB_ADD(zb_error);
    else{
        if(count)ze_last_seq=j->seq;
        zd_dropped+=q->count-count;
        zd_paired+=count==2;
        zd_linear+=j->linear;
        zb_returned+=count;
        zb_exact_user+=count;
        for(unsigned i=0;i<count;i++){
            const struct zb_row *r=&q->rows[i];
            unsigned key=zb_key(r->top,r->bottom);
            struct zb_cache *slot=&zb_entries[key>>25];
            if(zb_lock(&slot->lock)){
                memcpy(&slot->row,r,sizeof(*r));
                memcpy(slot->row.ref,reply.pixels[i],1024);
                ZB_SET(slot->key,key);ZB_SET(slot->lock,0);
            }
        }
    }
    zd_jobs[zd_drained++]=*j;
    ZB_SET(zb_status,(!valid || zd_drained>=ZD_LIMIT)?5:0);
}
static void zb_poll(void *fd){
    (void)fd;
    if(!ZB_GET(zb_active) || !zb_lock(&zd_busy))return;
    if(ZB_GET(zb_active)){
        ze_polls++;
        uint64_t now=micros(mach_absolute_time());
        if(zf_last){
            uint64_t elapsed=now-zf_last;
            zf_total+=elapsed;
            if(elapsed>zf_peak)zf_peak=elapsed;
            if(elapsed>10000)zf_late++;
        }
        zf_last=now;
        unsigned state=ZB_GET(zb_status);
        if(state<6)zf_poll_state[state]++;
        if(state==2 && zd_change(2,1)){
            uint64_t t=micros(zb_capture.first);
            state=now>t && now-t>=1000 ? 3 : 2;
            if(state==2)zf_wait++;
            ZB_SET(zb_status,state);
        }
        if(ZB_GET(zf_deadline) && state!=4){
            if(state==0 || state==2 || state==3)(void)zd_change(state,5);
        }else if(state==3){
            unsigned window=0;
            int rc=ioctl(zd_fd,_IOR('H',41,unsigned),&window);
            if(rc || window!=1){
                if(!rc || errno!=EINTR)ZB_SET(zb_status,5);
                ZB_SET(zd_busy,0);
                return;
            }
            uint64_t t=micros(zb_capture.first);
            if(now>t && now-t>zf_age)zf_age=now-t;
            if(!ioctl(zd_fd,_IOW('H',44,struct zd_batch),&zb_capture)){
                ZB_ADD(zd_queued);zd_sent+=zb_capture.count;
                ZB_SET(zb_status,4);
            }else{
                unsigned e=(unsigned)errno;
                if(!ze_fail++)ze_first=e;
                ze_err=e;
                if(e==EPERM || e==EBADF || e==ENOTTY)ZB_SET(zb_status,5);
            }
        }else if(state==4)zd_receive();
    }
    ZB_SET(zd_busy,0);
}
#ifndef ZE_MANUAL_POLLS
/* The queue doing z6_start can be occupied until the final UP. Poll on a
 * bounded independent thread. No waits, dispatch or syscalls on the draw path. */
static void *ze_service(void *fd){
    pthread_set_qos_class_self_np(QOS_CLASS_DEFAULT,0);
    for(unsigned i=0;i<12000 && ZB_GET(zb_active) && ZB_GET(zb_status)!=5;i++){
        zb_poll(fd);
        if(ZB_GET(zb_active))usleep(2000);
    }
    return NULL;
}
static void ze_fallback_poll(void *fd){
    if(!ZB_GET(zb_active) || ZB_GET(zb_status)==5)return;
    zb_poll(fd);
    if(ZB_GET(zb_active) && ZB_GET(zb_status)!=5)
        dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW,8000000),
                  dispatch_get_global_queue(QOS_CLASS_DEFAULT,0),fd,ze_fallback_poll);
}
#endif
static void zb_start(void *fd){
    uint32_t top[256],bottom[256],ref[256],test[256];
    zb_buf a={top,1,256,1024},b={bottom,1,256,1024},c={ref,1,256,1024};
    unsigned fail=0;
    for(unsigned j=0;j<256;j++){
        for(unsigned i=0;i<256;i++){
            top[i]=(i<<24)|(i<<16)|((i/2)<<8);
            bottom[i]=0x01010101u*j;
        }
        if(ZB_ORIG(&a,&b,&c,16)){fail++;break;}
        z16b_over((const void *)top,(const void *)bottom,(void *)test,256);
        fail+=memcmp(ref,test,1024)!=0;
    }
    uint64_t lib=0,vec=0;
    for(unsigned i=0;i<128;i++){
        top[i]^=i>1?0x00000100u:0;
        uint64_t t=mach_absolute_time();
        if(ZB_ORIG(&a,&b,&c,16)){fail++;break;}
        uint64_t m=mach_absolute_time();
        z16b_over((const void *)top,(const void *)bottom,(void *)test,256);
        __asm__ volatile("" ::: "memory");
        uint64_t e=mach_absolute_time();
        lib+=m-t;vec+=e-m;
        fail+=memcmp(ref,test,1024)!=0;
    }
    #undef z16b_over
    ZB_SET(zb_accel,!fail && vec && vec*10<lib*9);
    say("manet-z16b: compare=%u lib=%llu vec=%llu enabled=%u\n",fail,lib,vec,ZB_GET(zb_accel));
    zd_fd=(int)(intptr_t)fd;
    ZB_SET(zb_active,1);
#ifndef ZE_MANUAL_POLLS
    pthread_t thread;
    ze_start_error=(unsigned)pthread_create(&thread,NULL,ze_service,fd);
    if(!ze_start_error)pthread_detach(thread);
    else ze_fallback_poll(fd);
#else
    zb_poll(fd);
#endif
}
static void zb_stop(void){
    ZB_SET(zb_active,0);
    /* Bounded wait on the utility queue only. Quiesce the poller and drain
     * the last retired GPU result even after the final UP closed writes. */
    for(unsigned i=0;!zb_lock(&zd_busy);i++){
        if(i>=40){say("manet-z16d: drain timeout\n");return;}
        usleep(2000);
    }
    for(unsigned i=0;i<40 && ZB_GET(zb_status)==4;i++){
        zd_receive();
        if(ZB_GET(zb_status)==4)usleep(2000);
    }
    say("manet-z16e: poll=%u probes=%u valid=%u failed=%u first=%u last=%u reads=%u rxerr=%u thread=%u state=%u\n",
        ze_polls,ZB_GET(ze_probes),ZB_GET(ze_valid),ze_fail,ze_first,ze_err,ze_reads,ze_rxerr,
        ze_start_error,ZB_GET(zb_status));
    say("manet-z16f: service gaps=%u other=%u timed=%u distinct=%u same=%u wait=%u late=%u total=%llu peak=%llu age=%llu pair=%llu\n",
        ZB_GET(zf_gap),ZB_GET(zf_other),ZB_GET(zf_timed),ZB_GET(zf_distinct),ZB_GET(zf_same),zf_wait,zf_late,
        (unsigned long long)zf_total,(unsigned long long)zf_peak,(unsigned long long)zf_age,
        (unsigned long long)ZB_GET(zf_pair_age));
    say("manet-z16f: states %u %u %u %u %u %u\n",zf_poll_state[0],zf_poll_state[1],zf_poll_state[2],
        zf_poll_state[3],zf_poll_state[4],zf_poll_state[5]);
    zb_posted=zd_sent-zd_dropped;
    unsigned attempts=ZB_GET(zb_attempts),hits=ZB_GET(zb_hits);
    say("manet-z16b: eligible=%u neon=%u bad=%u sent=%u recv=%u exact=%u reject=%u hits=%u\n",
        attempts,ZB_GET(zb_fast),ZB_GET(zb_bad),zb_posted,
        zb_returned,zb_exact_user,ZB_GET(zb_error),hits);
    for(unsigned i=0;i<zd_drained;i++){
        const struct zd_job *j=&zd_jobs[i];
        say("manet-z16d: batch=%u count=%u linear=%u src=%u sourceSid=%u seq=%u f=%u sid=%u fence=%u\n",
            j->tag,j->count,j->linear,j->src,j->sourceSid,j->seq,j->frame,j->sid,j->fence);
    }
    say("manet-z16d: queued=%u drained=%u captured=%u paired=%u linear=%u dropped=%u pending=%u cpu=%u reused=%u\n",
        ZB_GET(zd_queued),zd_drained,zd_sent,zd_paired,zd_linear,zd_dropped,ZB_GET(zd_queued)-zd_drained,
        (attempts-hits)*ZB_N,hits*ZB_N);
    ZB_SET(zd_busy,0);
}
