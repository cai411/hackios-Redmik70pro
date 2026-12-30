from pathlib import Path
def attach(parts):
    t=Path(__file__).parent
    def edit(name,a,b):
        k='manet-z'+name+'.inc'
        if parts[k].count(a.encode())!=1:raise ValueError((k,a))
        parts[k]=parts[k].replace(a.encode(),b.encode())
    for name in ('manet-z22-abi.h','manet-z22-geometry.h','manet-z22a-stripe.h','manet-z79-sample.inc'):
        parts[name]=(t/name).read_bytes()
    # Smaller valid spans use the same bounds and padded 828-wide grid.
    k='manet-z22a-stripe.h'
    assert parts[k].count(b'n<513')==1
    parts[k]=parts[k].replace(b'n<513',b'n<64')
    edit('23-client','static unsigned c74_saved;', '''static unsigned c74_saved,c78_sent;
static void c78_init(void);
static void c78_dump(void);''')
    edit('23-client','    c24_init();','    c24_init();c78_init();')
    edit('23-client','    c56_dump();','    c78_dump();c56_dump();')
    edit('72-budget','c23_sent>=CA23_LIMIT','c23_sent+c78_sent>=CA23_LIMIT')
    edit('72-budget','c23_sent-c72_full<','c23_sent+c78_sent-c72_full<')
    edit('41-plane','#include "manet-z76-live.inc"','#include "manet-z76-live.inc"\n#include "manet-z79-sample.inc"')
    edit('16e-render','    unsigned mode=k ?','    if(!ZB_GET(zc_reject[k]) && c78_sample(k,ref,sd,n,dst,flags))return;\n    unsigned mode=k ?')
    edit('56-clock','static inline void c56_mark(unsigned k,uint64_t start){', '''static uint64_t c78_first[4][4];
static inline void c56_mark(unsigned k,uint64_t start){
    unsigned p=ZB_GET(c56_phase);
    if(start && p>=2 && p<=4 && k<4 && start>=ZB_GET(c56_base[p-1])){
        uint64_t prev=ZB_GET(c78_first[p-1][k]);
        while((!prev || start<prev) && !__atomic_compare_exchange_n(&c78_first[p-1][k],&prev,start,0,__ATOMIC_RELAXED,__ATOMIC_RELAXED)){}
    }''')
    edit('56-clock','static void c56_dump(void){',r'''static void c56_dump(void){
    for(unsigned i=1;i<4;i++){
        uint64_t *a=c78_first[i];
        say("manet-z78t: p=%u draw=%llu desktop=%llu bind=%llu finish=%llu\n",2*i+2,
            (unsigned long long)ZB_GET(a[0]),(unsigned long long)ZB_GET(a[1]),
            (unsigned long long)ZB_GET(a[2]),(unsigned long long)ZB_GET(a[3]));
    }''')
    edit('60-pacing','struct c60_row {uint64_t start,end,begin,done;};','''#include <time.h>
static uint64_t c78_cpu(void){
    struct timespec t;
    if(clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t))return 0;
    return (uint64_t)t.tv_sec*1000000+t.tv_nsec/1000;
}
struct c60_row {uint64_t start,end,begin,done,cpu;};''')
    edit('60-pacing','    r->start=z23_now();','    uint64_t cpu=c78_cpu();\n    r->start=z23_now();')
    edit('60-pacing','    r->end=z23_now();','    r->end=z23_now();\n    uint64_t endcpu=c78_cpu();r->cpu=cpu && endcpu>=cpu?endcpu-cpu:0;')
    edit('60-pacing','    unsigned first=c60_n>64?',r'''    for(unsigned i=c60_n>128?c60_n-128:0;i<c60_n;i++){
        struct c60_row *e=c60_rows+(i&127);
        if(e->end>=e->start+4000)say("manet-z78e: id=%u start=%llu end=%llu cpu=%llu\n",
            i,(unsigned long long)e->start,(unsigned long long)e->end,(unsigned long long)e->cpu);
    }
    unsigned first=c60_n>64?''')
    parts['manet-z80-cc.inc']=(t/'manet-z80-cc.inc').read_bytes()
    edit('60-pacing','static void c60_report(void){','#include "manet-z80-cc.inc"\nstatic void c60_report(void){\n    c79_report();')
    edit('23-link','    z23_actions[action]++;','    z23_actions[action]++;\n    if(action==Z23_UP)c79_after_up();')
    parts['probe25.m']+=b'''
int manet_z79_protected(void (*fn)(void)){
    @autoreleasepool {
        @try { fn();return 1; }
        @catch(id ex) { (void)ex;return 0; }
    }
}
'''
    # A histogram of inactive texture buckets cannot supply image jobs
    # when only a single direct row is available. Avoid snapshots in this
    # case on the other gestures as well, while keeping real swap epochs.
    edit('26-client','(g==2 || (g==1 && ZB_GET(c76_held)>=2))','(g==2 || g==1)')
    return parts
