/* Reuse the instrumented var52v register model and the staged 4K map. */
#define manet_lifecycle_test old_lifecycle
#include "manet-smmu-lifecycle-test.c"
#undef manet_lifecycle_test
#include "manet-a750-hfi.h"
#include "manet-a750-session.h"
static struct b53 b;
static bool b53_test_window(void);
#define main b53_clock_regression
#define scenario clock_scenario
#include "clock.c"
#undef scenario
#undef main
#define regs gmu
_Static_assert(sizeof(regs)>=0x36208,"GMU mapping must include counter seed");
static uint32_t backup[8192],bus[2];
#ifdef B6_HOST
static uint32_t rings[4096],backing[18432];
static bool owns_reset(void){return m.lease && m.handler;}
#else
static uint32_t rings[18432];
#endif
static enum b53_result window_result;
static bool b53_test_window(void){
    assert(cc[0x931c/4]==0x303 && cc[0x93f0/4]==0x505 && (gcc_vote&0x8000));
    window_result=b53_run(&b);
    return window_result!=B53_HOLD;
}
static unsigned scenario,init_calls,released,doorbells;
static bool ready(void){
    return m.lease && m.handler && m.clean && !m.reg[0x48/4] && !m.reg[(CB+0x58)/4];
}
static bool scm(uint32_t id,uint32_t v,uint64_t *a){
    if(id==0xc2000601){
        assert(v==0x02002801 && !m.writes);
        *a=scenario!=2;
        return true;
    }
    assert(id==0x42002801 && v==9 && m.reg[ROUTE/4]==2);
    init_calls++;
    return scenario!=3;
}
static bool undo(void){assert(init_calls==1);return scenario!=12;}
static void step(void){
    if(b.phase==B_UNHALT && scenario!=4) bus[1]=0;
    if(b.phase==B_RELEASE && !regs[0x16000/4]){
        assert(!bus[0] && !bus[1] && init_calls==1 && m.reg[ROUTE/4]==2);
        assert(regs[0x16614/4]==0x60020000);
        assert(!memcmp(regs+0x5000/4,b.firmware,476));
        assert(!memcmp(regs+0xcf98/4,b.firmware+8166,40));
        assert(!memcmp(regs+0xcfdc/4,b.firmware+8183,24));
        released++;
        if(scenario!=5) regs[0x16070/4]=0x100;
        regs[0x9700/4]=42;
    }
    if(b.phase==B_HFI && scenario!=6) regs[0x16600/4]=1;
    if(b.phase==B_QUERY && regs[0x16650/4]){
        assert(released==1 && rings[17]==4 && rings[212]==0x10030c &&
            rings[213]==125 && !rings[214] && rings[215]==0xfafafafa);
        doorbells++;
        regs[0x16650/4]=0;
        if(scenario==7) return;
        if(scenario==15) m.reg[(CB+0x58)/4]=2;
#ifdef B6_HOST
        if(scenario==21)m.lease=false;
        if(scenario==22)m.reg[0x48/4]=2;
#endif
        rings[16]=4;
        rings[1236]=0x1040c;
        rings[1237]=rings[212]^(scenario==8 ? (1<<20) : 0);
        rings[1238]=47;
        rings[1239]=scenario==9;
        rings[29]=scenario==14 ? 1024 : 4;
    }
    if(b.phase==B_RESET && scenario==13) regs[0x16000/4]=0;
    if(b.phase==B_DRAIN && scenario!=10){
        if(scenario==11) bus[1]=3;
        else bus[1]=bus[0];
    }
    if(b.phase==B_RESTORE && bus[0]==8) bus[1]=3;
}
static enum b53_result attempt(unsigned s,unsigned fail_at,unsigned after){
    scenario=s;
    init(NORMAL,s!=1);
    m.fail_at=fail_at;m.after=after;
    m.reg[CB/4]=0x3ddb671e;
    if(s==16) m.reg[CB/4]|=1;
    if(s==17) m.reg[SMR/4]=0x80000005;
    if(s==18) m.handler=false;
    if(s==19) m.clean=false;
    clock_scenario=0;
    reset_model();
    memset(rings,0,sizeof(rings));
#ifdef B6_HOST
    memset(backing,0,sizeof(backing));
    assert(manet_hfi_prepare(backing,0x60020000,18));
    if(s==23)backing[18431]=1;
    b.all_queues_checked=manet_hfi_valid(backing);
    memcpy(rings,backing,sizeof(rings));
    b.alias_bytes=s==24 ? 4096 : sizeof(rings);
    b.owns_reset=s==25 ? NULL : owns_reset;
    if(s==26)rings[4095]=1;
    if(s==27)rings[7]^=4096;
#else
    assert(manet_hfi_prepare(rings,0x60020000,18));
#endif
    bus[0]=8;bus[1]=3;
    released=init_calls=doorbells=0;
    b.undo_scm=s==20 ? NULL : undo;
    window_result=(enum b53_result)99;
    bool restored=manet_clock_switch(cc,gmu,smmu,&gcc_vote);
    enum b53_result r=window_result;
    assert(r<=B53_ACK && restored==(r!=B53_HOLD));
    if(restored) assert(pll_fully_restored() && gcc_vote==0xe0257f &&
        !cc[0x931c/4] && !cc[0x93f0/4]);
    else assert(cc[0x931c/4]==0x303 && cc[0x93f0/4]==0x505);
    if(r==B53_REFUSED) assert(!m.writes && !init_calls);
    if(r==B53_ACK || r==B53_ABORTED){
        assert(bus[0]==8 && bus[1]==3 && regs[0x16000/4]==1 && !regs[0x9700/4]);
        assert(m.reg[CB/4]==0x3ddb671e && m.reg[ROUTE/4]==FAULT && !m.reg[SMR/4]);
        assert(!memcmp(regs+0x5000/4,backup,sizeof(backup)));
        for(unsigned i=0x20;i<=0x2c;i+=4) assert(m.reg[(CB+i)/4]==0x13579bdfu+i);
    }
    return r;
}
void manet_lifecycle_test(const ArmSmmu4KConfig *cfg,const ArmSmmu4KResult *res,
    const uint32_t *fw){
    b=(struct b53){
        .io={&m,sizeof(m.reg),read32,read64,write32,write64,barrier},
        .ctx={.lower=cfg,.lower_tables=res,.id0=0x4c017e18,.id2=0x5511,.asid=2,.coherent_walk=1},
        .ready=ready,.scm=scm,.sync=step,.wait100us=step,.gmu=regs,.halt=bus,
        .hfi=rings,.firmware=fw,.backup=backup,.ticks=9876543210ULL};
    assert(attempt(0,0,0)==B53_ACK && b.value==47 && doorbells==1);
    unsigned count=m.calls,n=0;
    for(unsigned s=1;s<=20;s++){
        enum b53_result expected=(s<=2 || s>=16) ? B53_REFUSED :
            ((s>=5 && s<=9) || s==14) ? B53_ABORTED : B53_HOLD;
        assert(attempt(s,0,0)==expected);
        if(s==4) assert(!released);
#ifdef B6_HOST
        if(s==15)assert(released && regs[0x16000/4]==1 && m.reg[ROUTE/4]==2);
#endif
    }
    for(unsigned i=1;i<=count;i++){
        enum b53_result r=attempt(0,i,0);
        assert(m.hit && (r==B53_REFUSED || r==B53_HOLD ||
            (r==B53_ABORTED && b.failed==B_RELEASE && !released && !m.write_failed)));
        n++;
        if(m.write_failed){
            assert(attempt(0,i,1)==B53_HOLD && m.hit);
            n++;
        }
    }
#ifdef B6_HOST
    assert(attempt(21,0,0)==B53_HOLD && released && !regs[0x16000/4]);
    assert(attempt(22,0,0)==B53_HOLD && released && regs[0x16000/4]==1);
    for(unsigned s=23;s<=27;s++)assert(attempt(s,0,0)==B53_REFUSED && !m.writes);
    printf("var53b6 simulated GET_VALUE=47, 28 scenarios, %u SMMU faults, no false ACK\n",n);
#else
    printf("var53b simulated GET_VALUE=47, 21 scenarios, %u SMMU faults, no false ACK\n",n);
#endif
}
