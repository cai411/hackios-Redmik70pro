"""Run z16f1 client and z16e worker with simulated Sover, IO, time and hardware on Linux."""
from pathlib import Path
import tempfile
import subprocess

tools=Path(__file__).resolve().parent
drivers=Path.home()/'manet-build/var53c37z16e-clean/hk/drivers'
gpu=(drivers/'board/manet-var53c23-batches.h').read_text()
worker=(tools/'manet-z16e-worker.inc').read_text()
assert worker in gpu
client=(tools/'manet-z16f1-client.inc').read_text()
client=client.replace('#include "manet-z16d-row.h"','').replace('#include "manet-z16b-blend.h"','')
client=client.replace('lib=%llu vec=%llu','lib=%lu vec=%lu') # Linux x86_64 uint64_t
transport=(drivers/'board/input.c').read_text()
begin=transport.index("    if (cmd==_IOW('H',44,")
end=transport.index("    if (cmd==_IOW('H',40,",begin)
source=r'''
#define _DEFAULT_SOURCE
#ifdef ZE_THREAD_TEST
#define pthread_set_qos_class_self_np(qos,flags) ((void)0)
#else
#define ZE_MANUAL_POLLS 1
#endif
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <sys/ioctl.h>
#include <pthread.h>
#include "manet-z16d-row.h"
static unsigned z16_state=1, v_enabled=1, manet_z16_window=1, allowed=1;
#include "manet-z16e-worker.inc"
static int manet_z16_reader(void){return allowed;}
static int transport(unsigned long cmd, void *data) {
''' + transport[begin:end] + r'''
    return ENOTTY;
}
static int mock_ioctl(int fd,unsigned long cmd,void *data) {
    assert(fd==42);
    errno=transport(cmd,data);
    return errno?-1:0;
}
#define ioctl mock_ioctl
#define say printf
#define dispatch_after_f(a,b,c,d) ((void)c)
static uint64_t stamp;
static uint64_t mach_absolute_time(void){return __atomic_add_fetch(&stamp,1,__ATOMIC_RELAXED);}
static uint64_t micros(uint64_t t){return t;}
static void epoch(void){__atomic_store_n(&stamp,0,__ATOMIC_RELAXED);}
#define pthread_create(t,a,start,arg) (epoch(),pthread_create(t,a,start,arg))
static void z16b_over(const void *a,const void *b,void *d,unsigned n){
    const uint8_t *x=a,*y=b;
    uint8_t *out=d;
    for(unsigned i=0;i<n;i++){
        unsigned inv=255-x[4*i+3];
        for(unsigned k=i*4;k<i*4+4;k++){
            unsigned v=x[k]+(y[k]*inv+127)/255;
            out[k]=v<=255?v:255;
        }
    }
}
void zf_over(const uint8_t *a,const uint8_t *b,uint8_t *d,unsigned n){z16b_over(a,b,d,n);}
int zf_candidate(const uint8_t *a){
    for(unsigned i=3;i<1024;i+=4)if(a[i] && a[i]!=255)return 1;
    return 0;
}
''' + client + r'''
ssize_t ZB_ORIG(const zb_buf *a,const zb_buf *b,const zb_buf *c,uint32_t flags) {
    assert(flags==16);
    z16b_over(a->data,b->data,c->data,ZB_N);
    return 0;
}
enum { N=384*56, PAD=32 };
static uint32_t f[N+2*PAD], b[N+2*PAD], p[N+2*PAD];
static uint32_t fore[512],back[512],out[512];
static void fill(struct zd_batch *x,unsigned tag) {
    memset(x,0,sizeof(*x));
    x->tag=tag;x->count=2;x->first=101;x->last=103;x->linear=1;
    for(unsigned r=0;r<2;r++){
        struct zb_row *row=&x->rows[r];
        row->tag=tag;row->width=256;
        for(unsigned i=0;i<256;i++){
            fore[256*r+i]=row->top[i]=0x80401000u+(i%128)+r;
            back[256*r+i]=row->bottom[i]=0xff001040u+(i<<16)+r;
        }
        z16b_over(row->top,row->bottom,row->ref,256);
    }
}
static void blend(unsigned offset){
    zb_buf a={fore+offset,1,256,1024},b1={back+offset,1,256,1024},c={out+offset,1,256,1024};
    assert(!zb_blend(&a,&b1,&c,16));
}
static void *other(void *arg){
    blend(256);
    return arg;
}
static void consume(unsigned seq,unsigned count,unsigned diff,unsigned guard) {
    for(unsigned i=0;i<N+2*PAD;i++) {
        f[i]=0x10000000+i; b[i]=0x20000000+i; p[i]=0x30000000+i;
    }
    assert(zb_stage(f+PAD,b+PAD,seq,seq+100,seq+300,100*seq,100*seq+90));
    assert(zb_state==3 && zb_out.job.count==count);
    struct zd_reply reply;
    assert(!manet_zb_recv(&reply));
    for(unsigned i=0;i<count*256;i++) {
        unsigned j=PAD+(i/16)*384+368+i%16;
        assert(j==PAD+zb_at(i));
        assert(f[j]==zb_pending.rows[i/256].top[i%256]);
        assert(b[j]==zb_pending.rows[i/256].bottom[i%256]);
        z16b_over(f+j,b+j,p+j,1);
    }
    if(diff) p[PAD+zb_at(count*256-1)]^=1u<<16;
    zb_readback(seq,p+PAD,b+PAD);
    for(unsigned i=0;i<N+2*PAD;i++) {
        bool extra=i>=PAD && i<PAD+count*16*384 && (i-PAD)%384>=368;
        if(extra) assert(!p[i] && !b[i]);
        else assert(f[i]==0x10000000+i && b[i]==0x20000000+i && p[i]==0x30000000+i);
    }
    zb_finish(guard);
    assert(zb_state==4 && !manet_zb_send(&zb_pending));
    assert(zb_out.mismatch==(guard?count*256+1:diff));
}
#ifdef ZE_THREAD_TEST
static void await_state(unsigned expected) {
    for(unsigned i=0;i<2000 && ZB_GET(zb_status)!=expected;i++)usleep(500);
    assert(ZB_GET(zb_status)==expected);
}
int main(void) {
    struct zd_batch x;
    (void)other;
    zb_start((void*)42);
    assert(!ze_start_error);
    zf_window(4,3);assert(zf_limit==104);
    for(unsigned i=1;i<=16;i++) {
        fill(&x,i);
        fore[32]^=i;
        fore[288]^=i;
        __atomic_store_n(&stamp,100*i,__ATOMIC_RELAXED);
        zb_attempts=(i-1)*31;
        blend(0);
        /* Interleaved opaque and duplicate spans cannot consume slot two. */
        uint32_t row[256];memcpy(row,fore+256,1024);
        memset(fore+256,255,1024);blend(256);
        memcpy(fore+256,row,1024);
        blend(0);
        blend(256);
        await_state(4);
        assert(ZB_GET(zb_state)==2);
        consume(i,zb_pending.count,0,0);
        await_state(0);
        assert(zd_drained==i && ze_last_seq==i);
    }
    zb_stop();
    assert(zf_peak<=zf_total && zf_peak<1000 && !zf_late);
    assert(zd_paired==16 && zf_gap==16 && zf_same==16 && zd_queued==16 && zd_drained==16 && !zb_error);
    assert(zb_returned==zb_exact && !ze_fail && !ze_rxerr && !zb_bad);
    puts("z16f1 independent worker served and recovered 16 consecutive batches");
}
#else
int main(void) {
    struct zd_batch x;
    struct zd_reply reply;
    fill(&x,1);
    assert(zd_valid(&x));
    #define REJECT(expr) do { struct zd_batch q=x; expr; assert(!manet_zb_send(&q) && !zb_state && !zb_tag); } while(0)
    REJECT(q.tag=2); REJECT(q.tag=0); REJECT(q.tag=ZD_LIMIT+1);
    REJECT(q.count=0); REJECT(q.count=3); REJECT(q.count=1);
    REJECT(q.linear=2); REJECT(q.reserved=1); REJECT(q.first=0); REJECT(q.last=100);
    REJECT(q.rows[0].tag=2); REJECT(q.rows[1].width--); REJECT(q.rows[1].top[255]=0x40410000);
    REJECT(q.rows[0].bottom[0]=0x80810000);
    REJECT(memset(q.rows[1].top,0,1024));
    v_enabled=0;REJECT((void)0);v_enabled=1;
    z16_state=2;REJECT((void)0);z16_state=1;
    unsigned long put=_IOW('H',44,struct zd_batch),get=_IOR('H',45,struct zd_reply);
    allowed=0;assert(transport(put,&x)==EPERM && transport(get,&reply)==EPERM);allowed=1;
    manet_z16_window=0;assert(transport(put,&x)==EPERM && transport(get,&reply)==EPERM);
    manet_z16_window=1;assert(transport(get,&reply)==EAGAIN);
    zb_start((void*)42);
    zf_window(1,0);assert(zf_limit==24);
    epoch();zf_last=zf_total=zf_peak=0; /* New display epoch after the microbenchmark. */
    stamp=100;blend(0);assert(zb_status==2);blend(256);assert(zb_status==3);
    v_enabled=0;zb_poll((void*)42);
    assert(zb_status==3 && ze_fail==1 && ze_first==EBUSY && !zb_state);
    v_enabled=1;zb_poll((void*)42);assert(zb_status==4 && zb_state==2);
    assert(!manet_zb_send(&x));
    assert(!zb_stage(f,b,0,100,300,1,90) && zb_state==2); /* future */
    consume(1,2,0,0);zb_poll((void*)42);
    assert(zb_returned==2 && zd_paired==1 && zd_linear==1 && !zb_state);
    memset(out,0,sizeof(out));blend(256);
    assert(zb_hits && !memcmp(out+256,x.rows[1].ref,1024));
    fore[256+48]^=1;blend(256);assert(zb_hits==1);
    /* Nonadjacent invocation breaks a pair. */
    stamp=200;fore[32]^=1;zb_attempts=31;blend(0);zd_split();blend(256);
    assert(zb_status==3 && zb_capture.count==1);
    zb_poll((void*)42);consume(2,1,0,0);zb_poll((void*)42);
    /* Other threads cannot supply row two. Expired candidates seal as singles. */
    pthread_t thread;
    stamp=300;fore[33]^=1;zb_attempts=62;blend(0);assert(zb_status==2);
    #undef pthread_create
    assert(!pthread_create(&thread,NULL,other,NULL));assert(!pthread_join(thread,NULL));
    assert(zb_status==2 && zf_other==1);zb_attempts+=385;blend(256);
    assert(zb_status==3 && zb_capture.count==1 && zf_timed==1);
    zb_poll((void*)42);consume(3,1,0,0);zb_poll((void*)42);
    /* Overlapping the next swap degrades to a single. */
    stamp=400;fore[34]^=1;zb_attempts=93;blend(0);stamp=490;blend(256);
    assert(zb_status==3 && zb_capture.count==2);
    zb_poll((void*)42);consume(4,1,0,0);zb_poll((void*)42);
    assert(zd_dropped==1 && zd_paired==1);
    /* Stale first timestamp, no GPU work and no cache insertion. */
    stamp=495;fore[35]^=1;zb_attempts=124;blend(0);zb_poll((void*)42);
    assert(zb_status==2 && zf_wait==1);zd_split();zb_poll((void*)42);
    assert(!zb_stage(f,b,5,105,305,500,590) && zb_state==4);zb_poll((void*)42);
    assert(zd_dropped==2 && zd_drained==5);
    /* Delayed utility submission uses a previous source. Drain after UP. */
    stamp=520;fore[36]^=1;zb_attempts=155;blend(0);blend(256);zb_poll((void*)42);
    consume(6,2,0,0);
    assert(zb_out.job.src==105 && zb_out.job.sourceSid==305 && zb_out.job.frame==106);
    manet_z16_window=2;assert(transport(put,&x)==EPERM);
    allowed=0;assert(transport(get,&reply)==EPERM);allowed=1;
    zf_window(4,4);assert(zf_limit==128 && zf_deadline==stamp);
    zb_stop();
    assert(!zb_state && !zb_status && !zb_error && zd_queued==6 && zd_drained==6);
    /* Closing an unsent candidate neither sends it nor blocks the reader. */
    zb_active=1;zb_status=3;zf_deadline=0;
    unsigned nfail=ze_fail;
    zb_poll((void *)42);
    assert(zb_status==5 && ze_fail==nfail && !zd_busy && zd_queued==6);
    manet_z16_window=1;
    zb_status=3;zf_window(4,4);zb_poll((void *)42);
    assert(zb_status==5 && ze_fail==nfail && zd_queued==6);
    zb_active=0;
    assert(zf_peak<=zf_total && zf_peak<1000 && !zf_late);
    assert(zd_paired==2 && zb_posted==7 && zb_returned==7 && zb_exact_user==7);
    for(unsigned i=7;i<=9;i++){
        fill(&x,i);x.first=i*100+1;x.last=i*100+4;
        assert(manet_zb_send(&x));memset(&x,0,sizeof(x));
        consume(i,2,i==7,i==8);
        assert(manet_zb_recv(&reply) && reply.job.seq==i && reply.job.fence==0x3800+i);
        assert(!manet_zb_recv(&reply));
    }
    assert(zb_tested==13 && zb_exact==9 && zb_diff==514 && zb_max==1);
    assert(zb_tag==9 && zb_mixed_pixels==13*ZB_N);
    assert(ze_accepted==9 && ze_missing==1 && ze_split==1 && ze_invalid>0 && ze_idle>=3);
    assert(ze_reads>=6 && !ze_rxerr && ze_last_seq==6 && ze_valid>=zd_sent);
    puts("z16f1 two-row mailbox, source, fallback, cache, closed-window drain, guard and atlas isolation OK");
}
#endif
'''
with tempfile.TemporaryDirectory(prefix='manet-z16f1-worker-') as temp:
    for cc in ('gcc','clang-21'):
        exe=Path(temp)/cc
        subprocess.run([cc,'-std=c11','-O2','-Wall','-Wextra','-Werror',
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                        '-no-pie','-pthread','-I',str(tools),'-x','c','-','-o',str(exe)],
                       text=True,input=source,check=True)
        print(cc,flush=True)
        subprocess.run([exe], check=True)
        subprocess.run([cc,'-std=c11','-O2','-Wall','-Wextra','-Werror','-DZE_THREAD_TEST',
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                        '-no-pie','-pthread','-I',str(tools),'-x','c','-','-o',str(exe)],
                       text=True,input=source,check=True)
        subprocess.run([exe], check=True)
