from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53c1-ring.h'
s=p.read_text()
k='static bool c11_run('
assert s.count(k)==1 and s.count('if(c16_warm==3){')==1
s=s.replace(k,r'''static unsigned c20_first,c24a_signal,c24a_missed;
static bool c24a_wait_pair(struct b5f_state *a)
{
    c24a_missed=0;
    __atomic_store_n(&c24.phase,3,__ATOMIC_RELEASE);
    hakios_say("manet-gpu: c24a ready=1 pair_before=%u\n",__atomic_load_n(&c20_first,__ATOMIC_ACQUIRE));
#ifndef B53_HOST
    uint64_t until=c22_now()+1200000000ULL;
    for(unsigned n=0;n<120 && !__atomic_load_n(&c20_first,__ATOMIC_ACQUIRE);n++){
        if(!c53_ready(a) || c22_now()>=until)break;
        assert_wait_timeout((event_t)&c20_first,THREAD_UNINT,10,NSEC_PER_MSEC);
        thread_block(THREAD_CONTINUE_NULL);
    }
#else
    (void)a;
#endif
    unsigned first=__atomic_load_n(&c20_first,__ATOMIC_ACQUIRE);
    c24a_missed=!first;
    hakios_say("manet-gpu: c24a pair=%u fallback=%u\n",first,c24a_missed);
    return first!=0;
}
'''+k).replace('if(c16_warm==3){','if(c16_warm==3 && c24a_wait_pair(a)){')
p.write_text(s)
p=d/'manet-var53c20-worker.h'
s=p.read_text().replace('static unsigned c20_first,c20_latest','static unsigned c20_latest')
k='void manet_c20_present(unsigned shown,unsigned layers,unsigned graphics,unsigned base);'
s=s.replace(k,'''void manet_c24a_prepare(void);
void manet_c24a_prepare(void)
{
    if(!__atomic_load_n(&c20_ready,__ATOMIC_ACQUIRE))return;
    unsigned zero=0;
    if(__atomic_compare_exchange_n(&c24a_signal,&zero,1,false,__ATOMIC_RELEASE,__ATOMIC_RELAXED)){
#ifndef B53_HOST
        thread_wakeup(&c24a_signal);
#endif
    }
}
'''+k)
s=s.replace('        thread_wakeup(&c20_first);','''        thread_wakeup(&c20_first);
        thread_wakeup(&c24a_signal);''')
s=s.replace('if(!first || !__atomic_compare_exchange_n','if((!first && !__atomic_load_n(&c24a_signal,__ATOMIC_ACQUIRE)) || !__atomic_compare_exchange_n')
s=s.replace('return ok && c22_state(0)==4 && c22_state(1)==4 &&','return ok && (c24a_missed || (c22_state(0)==4 && c22_state(1)==4)) &&')
a=s.index('static void c20_worker')
s=s[:a]+s[a:].replace('!__atomic_load_n(&c20_first,__ATOMIC_ACQUIRE)','!__atomic_load_n(&c20_first,__ATOMIC_ACQUIRE) && !__atomic_load_n(&c24a_signal,__ATOMIC_ACQUIRE)').replace('(event_t)&c20_first','(event_t)&c24a_signal')
p.write_text(s)
