#include "manet-z16b-row.h"
#include "manet-z16b-blend.h"
#include <sys/ioctl.h>
/* Match the packed vImage_Buffer ABI without importing unrelated SDK types. */
typedef struct { void *data; unsigned long height,width,rowBytes; } zb_buf;
extern ssize_t vImagePremultipliedAlphaBlend_BGRA8888(const zb_buf *,const zb_buf *,const zb_buf *,uint32_t);
#define ZB_ORIG vImagePremultipliedAlphaBlend_BGRA8888
#define ZB_GET(x) __atomic_load_n(&(x),__ATOMIC_ACQUIRE)
#define ZB_SET(x,v) __atomic_store_n(&(x),(v),__ATOMIC_RELEASE)
#define ZB_ADD(x) __atomic_fetch_add(&(x),1,__ATOMIC_RELAXED)
static unsigned zb_active,zb_accel,zb_attempts,zb_fast,zb_hits,zb_bad,zb_posted,zb_returned,zb_exact_user;
static unsigned zb_status,zb_error;
static struct zb_row zb_capture;
static struct zb_cache { unsigned lock,key; struct zb_row row; } zb_entries[32];
static unsigned zb_key(const void *a,const void *b){
    unsigned x,y,u,v;
    memcpy(&x,a,4); memcpy(&y,b,4);
    memcpy(&u,(const char *)a+508,4); memcpy(&v,(const char *)b+772,4);
    x=(x^u)*2654435761u+(y^v)*2246822519u;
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
/* No waiting, IPC, or memory allocation on the normal render path. */
static ssize_t zb_blend(const zb_buf *a,const zb_buf *b,const zb_buf *out,uint32_t flags){
    if(!ZB_GET(zb_active) || flags!=16 || a->height!=1 || b->height!=1 || out->height!=1 ||
       a->width!=ZB_N || b->width!=ZB_N || out->width!=ZB_N ||
       a->rowBytes!=1024 || b->rowBytes!=1024 || out->rowBytes!=1024 ||
       !a->data || !b->data || !out->data ||
       zb_partial(a->data,out->data,1024) || zb_partial(b->data,out->data,1024))
        return ZB_ORIG(a,b,out,flags);
    unsigned n=ZB_ADD(zb_attempts);
    unsigned key=zb_key(a->data,b->data);
    struct zb_cache *slot=&zb_entries[key>>27];
    if(ZB_GET(slot->key)==key && zb_lock(&slot->lock)){
        bool match=!memcmp(slot->row.top,a->data,1024) && !memcmp(slot->row.bottom,b->data,1024);
        if(match)memcpy(out->data,slot->row.ref,1024);
        ZB_SET(slot->lock,0);
        if(match){ZB_ADD(zb_hits);return 0;}
    }
    if(!(n&63u) && !ZB_GET(zb_status) && zb_lock(&zb_status)){
        struct zb_row *r=&zb_capture;
        r->width=ZB_N; r->tag=ZB_GET(zb_posted)+1;
        memcpy(r->top,a->data,1024);memcpy(r->bottom,b->data,1024);
        ssize_t rc=ZB_ORIG(a,b,out,flags);
        if(!rc && zb_mixed(r)){
            memcpy(r->ref,out->data,1024);
            uint32_t trial[ZB_N];
            z16b_over((const void *)r->top,(const void *)r->bottom,(void *)trial,ZB_N);
            if(memcmp(trial,r->ref,1024)){ZB_ADD(zb_bad);ZB_SET(zb_accel,0);}
            ZB_SET(zb_status,2);
        }else ZB_SET(zb_status,0);
        return rc;
    }
    if(ZB_GET(zb_accel)){
        z16b_over(a->data,b->data,out->data,ZB_N);
        ZB_ADD(zb_fast);
        return 0;
    }
    return ZB_ORIG(a,b,out,flags);
}
/* Run on a utility queue. Check all alpha / base-byte combinations with the
 * system implementation. Only select the vector path if it also wins locally. */
static void zb_start(void *fd);
static void zb_poll(void *fd){
    if(!ZB_GET(zb_active))return;
    unsigned state=ZB_GET(zb_status);
    if(state==2 && !ioctl((int)(intptr_t)fd,_IOW('H',42,struct zb_row),&zb_capture)){
        ZB_ADD(zb_posted);ZB_SET(zb_status,3);
    }else if(state==3){
        struct zb_reply reply;
        if(!ioctl((int)(intptr_t)fd,_IOR('H',43,struct zb_reply),&reply)){
            ZB_ADD(zb_returned);
            struct zb_row *r=&zb_capture;
            if(reply.tag!=r->tag || !reply.seq || reply.seq>900 || reply.mismatch ||
               memcmp(r->ref,reply.pixels,1024))ZB_ADD(zb_error);
            else{
                ZB_ADD(zb_exact_user);
                unsigned key=zb_key(r->top,r->bottom);
                struct zb_cache *slot=&zb_entries[key>>27];
                if(zb_lock(&slot->lock)){
                    memcpy(&slot->row,r,sizeof(*r));
                    memcpy(slot->row.ref,reply.pixels,1024);
                    ZB_SET(slot->key,key);ZB_SET(slot->lock,0);
                }
            }
            ZB_SET(zb_status,0);
        }
    }
    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW,8000000),dispatch_get_global_queue(QOS_CLASS_UTILITY,0),fd,zb_poll);
}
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
    ZB_SET(zb_accel,!fail && vec && vec*10<lib*9);
    say("manet-z16b: compare=%u lib=%llu vec=%llu enabled=%u\n",fail,lib,vec,ZB_GET(zb_accel));
    ZB_SET(zb_active,1);
    zb_poll(fd);
}
static void zb_stop(void){
    ZB_SET(zb_active,0);
    say("manet-z16b: eligible=%u neon=%u bad=%u sent=%u recv=%u exact=%u reject=%u hits=%u\n",
        ZB_GET(zb_attempts),ZB_GET(zb_fast),ZB_GET(zb_bad),ZB_GET(zb_posted),
        ZB_GET(zb_returned),ZB_GET(zb_exact_user),ZB_GET(zb_error),ZB_GET(zb_hits));
}
