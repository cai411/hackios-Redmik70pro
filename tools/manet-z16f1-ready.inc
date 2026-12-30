/* The current bundle runs a CA pacing initializer when loaded. Touch
 * compressed APFS file pages only before the actual display window.
 * The input thread, render thread and phase monitor never wait on this IO. */
#include <sys/stat.h>
static void z6_start(void *);
static unsigned zf1_prefetched,zf1_finished,zf1_polls,zf1_active;
static uint64_t zf1_io_us,zf1_requested,zf1_entered;
static int zf1_fd;
enum { ZF1_BYTES=1605107, ZF1_CHUNK=16384 };

static int zf1_phase(int fd){
    unsigned state=0;
    if(ioctl(fd,_IOR('H',41,unsigned),&state)!=0 || state>2)return -1;
    return (int)state;
}
static uint64_t zf1_time(void){return micros(mach_absolute_time());}
uint64_t manet_zf1_now(void){return zf1_time();}

static void zf1_prewarm(void *opaque){
    uint64_t start=zf1_time();
    unsigned n=0;
    int owner=(int)(intptr_t)opaque;
    int fd=-1;
    struct stat st;
    if(zf1_phase(owner)==0 && !access("/hakios/hakios/NativeAdrenoMetal.publish",F_OK))
        fd=open("/hakios/hakios/NativeAdrenoMetal.bundle/NativeAdrenoMetal",
                O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if(fd>=0){
        if(!fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_size==ZF1_BYTES){
            unsigned char bytes[ZF1_CHUNK];
            for(unsigned i=0;i<128 && n<ZF1_BYTES;i++){
                if(zf1_phase(owner)!=0)break;
                unsigned want=ZF1_BYTES-n;
                if(want>sizeof(bytes))want=sizeof(bytes);
                ssize_t got=read(fd,bytes,want);
                if(got<0 && errno==EINTR)continue;
                if(got<=0)break;
                n+=(unsigned)got;
            }
        }
        close(fd);
    }
    ZB_SET(zf1_io_us,zf1_time()-start);
    ZB_SET(zf1_prefetched,n);
    ZB_SET(zf1_finished,1);
}

/* Called synchronously from the private probe only after device, queue
 * and exported presenter have been validated. Phase 1 is still mandatory. */
int manet_zf1_queue_ready(void){
    if(zf1_active || zf1_phase(zf1_fd)!=1)return 0;
    zf1_active=1;
    notify_post("org.manet.warm16f");
    zb_start((void *)(intptr_t)zf1_fd);
    return zf1_phase(zf1_fd)==1;
}
static void zf1_start(void *opaque){
    zf1_fd=(int)(intptr_t)opaque;
    zf1_entered=zf1_time();
    if(zf1_phase(zf1_fd)!=1){
        say("manet-z16f1: closed before initialization\n");
        return;
    }
    z6_start(NULL);
    if(zf1_active)zb_stop();
    unsigned finished=ZB_GET(zf1_finished);
    say("manet-z16f1: start polls=%u read=%u bytes=%u io=%llu open=%llu enter=%llu active=%u\n",
        zf1_polls,finished,finished?ZB_GET(zf1_prefetched):0,
        (unsigned long long)(finished?ZB_GET(zf1_io_us):0),
        (unsigned long long)zf1_requested,(unsigned long long)zf1_entered,zf1_active);
    if(!zf1_active)return;
    for(unsigned i=0;i<8;i++){
        const struct zd_hid *e=&zd_events[i];
        if(timebase.denom && __atomic_load_n(&e->valid,__ATOMIC_ACQUIRE))
            say("manet-z16d: hid p=%u posted=%llu read=%llu start=%llu end=%llu\n",
                i+2,micros(e->posted),micros(e->read_at),micros(e->start),micros(e->end));
    }
    zc_dump();
    zf_dump();
}

static void z16_ready(void *opaque){
    static unsigned stable;
    int phase=zf1_phase((int)(intptr_t)opaque);
    if(phase<0 || phase==2 || ++zf1_polls>580){
        say("manet-z16u: no display window\n");
        return;
    }
    if(phase==1){
        zf1_requested=zf1_time();
        dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_DEFAULT,0),opaque,zf1_start);
        return;
    }
    if(ZB_GET(ready37) && ++stable==16)
        dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_UTILITY,0),opaque,zf1_prewarm);
    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW,NSEC_PER_SEC/2),
        dispatch_get_global_queue(QOS_CLASS_UTILITY,0),opaque,z16_ready);
}
