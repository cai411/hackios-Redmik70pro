/* Host exercise for the exact per-worker counters compiled into the library. */
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <pthread.h>
#define ZB_GET(x) __atomic_load_n(&(x),__ATOMIC_ACQUIRE)
#define ZB_ADD(x) __atomic_fetch_add(&(x),1,__ATOMIC_RELAXED)
#define say printf
static struct {unsigned numer,denom;} timebase={125,3};
static _Thread_local uint64_t timer;
static uint64_t mach_absolute_time(void){return ++timer;}
#include "manet-z21b-stats.h"

enum { THREADS=48, TRIALS=32768 };
static void row(unsigned phase,unsigned i){
    ZP_SCOPE(phase,i%ZP_STRIDE,i%ZP_OPS);
    if(i&1){
        __atomic_fetch_add(&profile.count->skipped,10,__ATOMIC_RELAXED);
        return;
    }
    __atomic_fetch_add(&profile.count->fast,(1ULL<<32)+7,__ATOMIC_RELAXED);
}
static void *worker(void *ignored){
    (void)ignored;
    for(unsigned i=0;i<TRIALS;i++){
        row(i%3+1,i);
        ZP_SCOPE(2,ZP_STRIDE,6);
        ZB_ADD(zp_worker()->fixed);
    }
    return NULL;
}
int main(void){
    pthread_t threads[THREADS];
    for(unsigned j=0;j<THREADS;j++)assert(!pthread_create(&threads[j],NULL,worker,NULL));
    for(unsigned j=0;j<THREADS;j++)assert(!pthread_join(threads[j],NULL));
    assert(zp_fixed()==THREADS*TRIALS && zp_assigned==THREADS);
    unsigned reference[3][ZP_STRIDE]={0},calls[ZP_OPS]={0};
    for(unsigned i=0;i<TRIALS;i++){
        reference[i%3][i%ZP_STRIDE]+=THREADS;
        if(i%3==1)calls[i%ZP_OPS]+=THREADS;
        calls[6]+=THREADS;
    }
    for(unsigned g=0;g<3;g++)for(unsigned b=0;b<ZP_STRIDE;b++){
        struct zp_count q=zp_sum(g,b);
        assert(q.calls==reference[g][b]);
        assert(q.fast==((b&1)?0:q.calls*((1ULL<<32)+7)));
        assert(q.skipped==((b&1)?q.calls*10:0));
    }
    for(unsigned k=0;k<ZP_OPS;k++){
        unsigned n=0,m=0;
        for(unsigned i=0;i<ZP_LANES;i++){
            struct zp_time t=zp_workers[i].timing[k];
            n+=t.calls;m+=t.samples;
            assert(t.ticks==t.samples && t.peak==(t.samples>0));
        }
        assert(n==calls[k] && m>n/100 && m<n/40);
    }
    zp_dump(0,0);
    puts("PASS 48 workers, 32 lanes, all bins, shared overflow, timed early returns");
}
