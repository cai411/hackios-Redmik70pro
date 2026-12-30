from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53c22-pair.h'
s=p.read_text()
s=s.replace('static struct c22_slot c22[2];',"""static struct c22_slot c22[2];
#ifndef B53_HOST
static unsigned c25_window;
#endif""")
k='    if(!frame || !sid || !p || stride<3312 || stride%4)return;'
assert s.count(k)==1
s=s.replace(k,k+"""
#ifndef B53_HOST
    if(!__atomic_load_n(&c25_window,__ATOMIC_ACQUIRE))return;
#endif""")
p.write_text(s)
p=d/'manet-var53c20-worker.h'
s=p.read_text()
a=s.index('    /* A notification')
b=s.index('        __atomic_store_n(&c20_ready',a)
s=s[:a]+r"""    static int delay;
    assert_wait_timeout((event_t)&delay,THREAD_UNINT,35000,NSEC_PER_MSEC);
    thread_block(THREAD_CONTINUE_NULL);
    hakios_say("manet-gpu: c25b window=1 wait_pair=1\n");
    __atomic_store_n(&c25_window,1,__ATOMIC_RELEASE);
    for(unsigned i=0;i<2450 && !__atomic_load_n(&c20_first,__ATOMIC_ACQUIRE);i++){
        assert_wait_timeout((event_t)&c24a_signal,THREAD_UNINT,100,NSEC_PER_MSEC);
        thread_block(THREAD_CONTINUE_NULL);
    }
    if(!__atomic_load_n(&c20_first,__ATOMIC_ACQUIRE)){
        __atomic_store_n(&c25_window,0,__ATOMIC_RELEASE);
"""+s[b:]
s=s.replace('    f5_finish(&c19.device);','    __atomic_store_n(&c25_window,0,__ATOMIC_RELEASE);\n    f5_finish(&c19.device);')
p.write_text(s)
