"""Exercise the exact z16f1 reader/queue gate on a fake clock and fake IO."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

tools=Path(__file__).resolve().parent
code=r'''
#define _DEFAULT_SOURCE
#include <assert.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#define ZB_GET(x) __atomic_load_n(&(x),__ATOMIC_ACQUIRE)
#define ZB_SET(x,v) __atomic_store_n(&(x),(v),__ATOMIC_RELEASE)
static unsigned phase,ready37,allowed=1,notify,stop,start,init,commit,open_calls,close_calls,rd,late,dumps;
static unsigned fail,early,ms,now;
static uint64_t mach_absolute_time(void){return ++now;}
static uint64_t micros(uint64_t n){return n;}
static struct { int denom; } timebase={1};
static struct zd_hid { unsigned valid;uint64_t posted,read_at,start,end; } zd_events[8];
static int fake_ioctl(int fd,unsigned long cmd,unsigned *out){
    assert(fd==42 && cmd==_IOR('H',41,unsigned));
    if(!allowed){errno=EPERM;return -1;}
    *out=phase;
    return 0;
}
static int fake_access(const char *path,int what){
    assert(!strcmp(path,"/hakios/hakios/NativeAdrenoMetal.publish") && what==F_OK);
    return fail==1?-1:0;
}
static int fake_open(const char *path,int flags){
    assert(!strcmp(path,"/hakios/hakios/NativeAdrenoMetal.bundle/NativeAdrenoMetal"));
    assert(flags==(O_RDONLY|O_CLOEXEC|O_NOFOLLOW));
    open_calls++;
    return fail==2?-1:24;
}
static int fake_stat(int fd,struct stat *s){
    assert(fd==24);s->st_mode=S_IFREG;s->st_size=1605107+(fail==3);
    return 0;
}
static ssize_t fake_read(int fd,void *data,size_t n){
    assert(fd==24 && n<=16384 && n>0 && phase==0);rd++;
    if(rd==2 && early)phase=1;
    if(fail==4)return 0;
    if(fail==5 || (fail==6 && rd==1)){errno=EINTR;return -1;}
    memset(data,0,n);return (ssize_t)n;
}
static int fake_close(int fd){assert(fd==24);close_calls++;return 0;}
#define access fake_access
#define open fake_open
#define read fake_read
#define close fake_close
#define ioctl fake_ioctl
#define fstat fake_stat
#define say(...) ((void)0)
static void notify_post(const char *key){
    assert(phase==1 && init && !strcmp(key,"org.manet.warm16f"));notify++;
}
static void zb_start(void *p){assert(p==(void *)42 && notify==1);start++;if(late==2)phase=2;}
static void zb_stop(void){assert(start==1 && !stop);stop++;}
static void zc_dump(void){dumps++;}
static void zf_dump(void){dumps++;}
enum { QOS_CLASS_DEFAULT=1,QOS_CLASS_UTILITY=2,DISPATCH_TIME_NOW=0,NSEC_PER_SEC=1000000000 };
#define dispatch_time(a,b) ((a)+(b))
#define dispatch_get_global_queue(q,f) ((q)+(f))
typedef void (*callback)(void *);
static callback pre,run_service,again;
static void dispatch_async_f(unsigned q,void *opaque,callback fn){
    assert(opaque==(void *)42);
    if(q==QOS_CLASS_DEFAULT){assert(!run_service);run_service=fn;}
    else {assert(q==QOS_CLASS_UTILITY && !pre);pre=fn;}
}
static void dispatch_after_f(unsigned n,unsigned q,void *opaque,callback fn){
    assert(n==500000000 && q==QOS_CLASS_UTILITY && opaque==(void *)42);
    ms+=500;again=fn;
}
#include "manet-z16f1-ready.inc"
static void z6_start(void *p){
    assert(!p && phase==1 && !notify && !start);
    init++;
    if(late==1)phase=2;
    if(manet_zf1_queue_ready())commit++;
    assert(!manet_zf1_queue_ready());
}
static void invoke(callback *src){
    callback f=*src;*src=NULL;assert(f);f((void *)42);
}
int main(int argc,char **argv){
    assert(argc==2);
    unsigned scenario=0;assert(sscanf(argv[1],"%u",&scenario)==1);
    again=z16_ready;
    if(scenario==9 || scenario==10 || scenario==11){
        allowed=scenario!=9;phase=scenario==10?2:scenario==11?9:0;
        invoke(&again);
        assert(!again && !run_service && !pre && !init);
        return 0;
    }
    if(scenario==12){
        phase=1;invoke(&again);assert(!pre && !again && run_service);
        invoke(&run_service);assert(init==1 && commit==1 && stop==1);return 0;
    }
    if(scenario==13){
        while(again){invoke(&again);assert(ms<=290000);}
        assert(!init && !pre && !run_service && zf1_polls==581);return 0;
    }
    for(int i=0;i<8;i++)invoke(&again);
    assert(!pre && !init && !open_calls);
    ready37=1;
    for(int i=0;i<16;i++)invoke(&again);
    assert(pre && !init && !run_service);
    if(scenario<=6)fail=scenario;
    early=scenario==7;
    if(scenario!=8)invoke(&pre);
    if(!scenario || fail==6)assert(zf1_prefetched==ZF1_BYTES && rd==98+(fail==6));
    if(fail && fail<6)assert(!zf1_prefetched);
    if(fail==5)assert(rd==128);
    if(early)assert(zf1_prefetched==2*ZF1_CHUNK);
    if(!early)for(int i=0;i<20;i++)invoke(&again);
    assert(!init && !notify && !start && !run_service && open_calls<=1 && close_calls<=1);
    phase=1;invoke(&again);
    assert(run_service && !again);
    if(scenario==14)phase=2;
    if(scenario==15 || scenario==16)late=scenario-14;
    invoke(&run_service);
    if(scenario==8){
        assert(commit && !zf1_finished);
        invoke(&pre);assert(!open_calls && !zf1_prefetched);
    }
    if(scenario==14)assert(!init && !start && !notify);
    else if(scenario==15)assert(init==1 && !start && !notify);
    else assert(init==1 && start==1 && stop==1 && notify==1 && dumps==2);
    assert(commit==(scenario<14));
    assert(!again && !run_service && !pre && manet_zf1_now());
}
'''
# Use libc's format checker but suppress the synthetic traces in normal runs.
code=code.replace('#define say(...) ((void)0)','#define say(...) do {if(0)printf(__VA_ARGS__);}while(0)')
code=code.replace('#include "manet-z16f1-ready.inc"',(tools/'manet-z16f1-ready.inc').read_text().replace(
    'posted=%llu read=%llu start=%llu end=%llu','posted=%lu read=%lu start=%lu end=%lu'))
with TemporaryDirectory() as tmp:
    for cc in ('gcc','clang-21'):
        path=Path(tmp)/cc
        run([cc,'-O2','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
             '-fno-sanitize-recover=all','-no-pie','-x','c','-','-o',path],check=True,input=code,text=True)
        for i in range(17):
            run([path,str(i)],check=True)
        print(cc,'17 window scenarios OK including denied, truncated, interrupted, delayed and closed cases')
