"""Run the presenter's original timer, trace and service code with a virtual clock."""
from pathlib import Path
import subprocess
import tempfile

from manet_var53c37z20e_log import measure

root=Path(__file__).resolve().parent
build=Path.home()/'manet-build/var53c37z20f-clean/hk/drivers'
fb=(build/'iokit/MiniIOMobileFramebuffer.cpp').read_text()
board=(build/'board/manet-var53c23-batches.h').read_text()

def include(dst,file):
    s=(root/file).read_text()
    if dst.count(s)!=1:
        raise RuntimeError(f'generated code differs from {file}')
    return s

code=r"""
#include <cassert>
#include <cstdio>
#include <cstdint>
#include <cstring>
static unsigned manet_phase37,critical,normal;
static uint64_t fVSyncTime;
#define thread_call_enter_delayed_with_leeway(...) (++critical)
#define thread_call_enter_delayed(...) (++normal)
static void arm(uint64_t now,uint64_t period){
"""+include(fb,'manet-z20d-sync.inc')+r"""
}
#define IOLog printf
#define IOSleep(x) ((void)0)
"""+include(fb,'manet-z20f-trace.inc')+r"""
enum { V_FRAMES=900 };
struct watch {unsigned latched;};
struct b5f_state {watch *w;};
struct v_slot {unsigned frame,sid,done,ok;uint64_t begin,end;};
struct d30_input {};
struct d30_reply {};
struct {unsigned previous,last_count;} d30;
static unsigned z11_branch=1,d30_available=1,c53_result[194],wraps,jobs,scenario;
static uint64_t now_ns,cold26;
static unsigned c53_pkt(unsigned,unsigned n){return n;}
static bool c33_kick(b5f_state *,uint32_t *ring,unsigned pos,unsigned end,unsigned seq){
    assert(end==377 && seq==0x29ff && pos>382 && pos<8190);
    assert(ring[pos]==8191-pos && ring[0]==376);
    for(unsigned k=pos+1;k<8192;k++)assert(!ring[k]);
    for(unsigned k=1;k<377;k++)assert(!ring[k]);
    wraps++;
    return true;
}
static bool c33_wait(b5f_state *,unsigned end,unsigned seq){return end==382 && seq==0x29ff;}
"""+include(board,'manet-z20e-live.inc')+r"""
static uint64_t c22_now(){return now_ns;}
static unsigned d31_present(bool live,const d30_input *,unsigned,unsigned frame,
        uint64_t begin,uint64_t end,volatile uint64_t *,d30_reply *){
    assert(live && d31_state==2 && !manet_d31_live());
    unsigned n=d31_begin(frame,21,begin,end);
    assert(n==V_FRAMES+jobs+1);
    __atomic_store_n(&d31_request,n,__ATOMIC_RELEASE);
    // Force return before completion, including a timeout at the deadline.
    assert(!d31_begin(frame+1,21,begin,end));
    return 0;
}
static bool d30_job(b5f_state *,uint32_t *,unsigned *head,void *,void *,unsigned n){
    v_slot &s=d31_slots[(n-1)&1];
    assert(n==V_FRAMES+jobs+1 && s.done+2==n && s.frame==100+jobs);
    assert(*head<7700);
    *head+=293;
    s.done=n;
    jobs++;
    return scenario!=3;
}
static void step();
#define assert_wait_timeout(...) ((void)0)
#define thread_wakeup(...) ((void)0)
#define thread_block(...) step()
#define hakios_say(...) ((void)0)
"""+include(board,'manet-z20e-service.inc')+r"""
static void step(){
    assert(manet_d31_live());
    now_ns+=scenario==2?1000000ULL:12000000000ULL;
    if(scenario)manet_d30(nullptr,1,100+jobs,1,2,nullptr,nullptr);
    assert(now_ns<=12000000000ULL);
}
int main(){
    arm(100,10);assert(fVSyncTime==110 && normal==1);
    manet_phase37=2;
    arm(143,10);assert(fVSyncTime==150 && critical==1);
    arm(160,10);assert(fVSyncTime==170);
    for(unsigned i=0;i<10000;i++){
        uint64_t prev=fVSyncTime,now=prev+(113*i)%99;
        arm(now,10);
        assert(fVSyncTime>now && fVSyncTime<=now+10 && (fVSyncTime-prev)%10==0);
    }
    manet_phase37=0;arm(fVSyncTime,10);assert(normal==2);
    watch w={};b5f_state a={&w};
    uint32_t ring[8192];
    for(scenario=0;scenario<4;scenario++){
        memset(ring,0xab,sizeof(ring));
        d31_state=jobs=wraps=now_ns=0;
        assert(d31_loop(&a,ring)==(scenario!=3));
        if(scenario!=3){
            assert(d31_state==3 && !manet_d31_live());
            assert(jobs==(scenario==0?0u:scenario==1?1u:900u));
            assert(!manet_d30(nullptr,1,1000,1,2,nullptr,nullptr));
            assert(scenario==2?wraps>1:wraps==scenario);
        }
    }
    for(unsigned p=2;p<=9;p++){
        uint64_t t=5000000000ULL+p*20000;
        d32_record({p,p+40,13,1,1,p,14336+p,4608000,1,200,1400,1900,900,
                    143,0,16,0,321,0,3150,20000,16000,42,t-13000,t-4000,t});
    }
    manet_d32_dump();
    for(unsigned i=8;i<2050;i++)d32_record({});
    assert(d32_committed==2048 && d32_lost==2 && d32_samples[0].p==2);
}
"""
with tempfile.TemporaryDirectory() as folder:
    exe=Path(folder)/'schedule'
    subprocess.run(['g++','-std=c++17','-Wall','-Werror','-O2','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-o',exe,'-'],input=code,text=True,check=True)
    samples=measure(subprocess.check_output([exe],text=True))
    assert samples['all_logged'] and samples['retained']['gpu']==8
    assert samples['retained']['swap_hz']==50 and samples['tail']['samples']==4
    print('PASS phase timing, idle close, late request, 900 jobs and wraps, failed job, trace round trip and capacity')
