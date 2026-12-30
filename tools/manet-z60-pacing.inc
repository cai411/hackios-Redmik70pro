/* Both processes use uptime. Only the input timestamp crosses threads.
 * Scheduling never waits for either the input reader or the GPU. */
#include "manet-z60-pacing.h"
static double (*c60_next)(id,SEL);
static double c60_wake(id obj,SEL cmd){
    double grid=c60_next(obj,cmd);
    uint64_t input=__atomic_load_n(&c60_input,__ATOMIC_ACQUIRE);
    if(!input)return grid;
    uint64_t now=z23_now();
    if(input>now || now-input>15000)return grid;
    __atomic_fetch_add(&c60_asked,1,__ATOMIC_RELAXED);
    double due=c60_target(grid,now,input);
    if(due<grid){
        __atomic_fetch_add(&c60_early,1,__ATOMIC_RELAXED);
        __atomic_fetch_add(&c60_saved,(unsigned)((grid-due)*1e6),__ATOMIC_RELAXED);
    }
    return due;
}
static void c60_install_wake(void){
    Class cls=objc_getClass("CAWindowServerDisplay");
    SEL sel=sel_registerName("nextWakeupTime");
    Method m=cls?class_getInstanceMethod(cls,sel):NULL;
    if(!m || method_getNumberOfArguments(m)!=2 || !method_getTypeEncoding(m) ||
        method_getTypeEncoding(m)[0]!='d')return;
    c60_next=(void *)method_getImplementation(m);
    if(!class_addMethod(cls,sel,(IMP)c60_wake,method_getTypeEncoding(m)))
        method_setImplementation(m,(IMP)c60_wake);
    __atomic_store_n(&c60_wake_installed,1,__ATOMIC_RELEASE);
}
/* SpringBoard main queue only. Never retain event or touch objects.
 * Request one flush of pending implicit work after returning from UIKit.
 * Coalesce a burst, expire stale requests and stop after two slow calls. */
struct c60_row {uint64_t start,end,begin,done;};
static struct c60_row c60_rows[128];
static unsigned c60_n,c60_queued,c60_slow,c60_flushes,c60_hook,c60_closed;
static uint64_t c60_last;
static Class c60_tx;
static SEL c60_flush_sel,c60_type;
static void (*c60_original)(id,SEL,id);
static void c60_flush(void *arg){
    (void)arg;
    c60_queued=0;
    if(c60_closed || !c60_n || !z23_link || !z23_clock.active)return;
    struct c60_row *r=c60_rows+c60_n-1;
    uint64_t now=z23_now();
    if(!c60_due(now,c60_last,r->end,c60_slow))return;
    c60_last=r->begin=now;
    ((void(*)(id,SEL))objc_msgSend)((id)c60_tx,c60_flush_sel);
    r->done=z23_now();
    c60_flushes++;
    if(r->done-now>8000)c60_slow++;
}
static void c60_event(id obj,SEL cmd,id event){
    if(!pthread_main_np() || !event || c60_closed || !z23_link || c60_n>=128 ||
       ((long(*)(id,SEL))objc_msgSend)(event,c60_type)!=0){
        c60_original(obj,cmd,event);return;
    }
    struct c60_row *r=c60_rows+c60_n++;
    r->start=z23_now();
    c60_original(obj,cmd,event);
    r->end=z23_now();
    if(c60_tx && z23_clock.active && !c60_queued && c60_due(r->end,c60_last,r->end,c60_slow)){
        c60_queued=1;
        dispatch_async_f(dispatch_get_main_queue(),NULL,c60_flush);
    }
}
static void c60_install_input(void){
    Class cls=objc_getClass("SpringBoard");
    SEL sel=sel_registerName("sendEvent:");
    Method m=cls?class_getInstanceMethod(cls,sel):NULL;
    c60_type=sel_registerName("type");
    Class event=objc_getClass("UIEvent");
    if(!event || !class_respondsToSelector(event,c60_type) || !m ||
        method_getNumberOfArguments(m)!=3 || !method_getTypeEncoding(m) ||
        method_getTypeEncoding(m)[0]!='v')return;
    char type[32]={0};
    method_getArgumentType(m,2,type,sizeof(type));
    if(type[0]!='@')return;
    c60_tx=objc_getClass("CATransaction");
    c60_flush_sel=sel_registerName("flush");
    if(!c60_tx || !class_respondsToSelector(object_getClass((id)c60_tx),c60_flush_sel))c60_tx=Nil;
    c60_original=(void *)method_getImplementation(m);
    if(!class_addMethod(cls,sel,(IMP)c60_event,method_getTypeEncoding(m)))
        method_setImplementation(m,(IMP)c60_event);
    c60_hook=1;
}
static void c60_report(void){
    c60_closed=1;
    say("manet-z60: hook=%u tx=%u touches=%u flushes=%u slow=%u\n",
        c60_hook,c60_tx!=Nil,c60_n,c60_flushes,c60_slow);
    unsigned first=c60_n>32?c60_n-32:0;
    for(unsigned i=first;i<c60_n;i++){
        struct c60_row *r=c60_rows+i;
        say("manet-z60: event=%u start=%llu end=%llu begin=%llu done=%llu\n",i,
            (unsigned long long)r->start,(unsigned long long)r->end,
            (unsigned long long)r->begin,(unsigned long long)r->done);
    }
}
