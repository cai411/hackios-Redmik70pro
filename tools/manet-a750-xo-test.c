/* Host simulation of the var52c clock and readback paths. */
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <string.h>
#include <stdarg.h>
static uint32_t cc[0x9800/4], gmu[0x18000/4], smmu[0x4000/4];
static unsigned fail, maps, samples, ready, mismatch, delta, ids, waits;
static const unsigned offsets[]={0x9318,0x93ec,0x93e8,0x911c,0x9148,0x913c,0x9144,0x7000};
#define NSEC_PER_USEC 1000
static uintptr_t ml_io_map(unsigned addr,unsigned len) {
    ++maps;
    if (maps==1) {
        assert(addr==0x3d68000 && len==sizeof(gmu));
        return fail==9 ? 0 : (uintptr_t)gmu;
    }
    assert(maps==2 && addr==0x3da0000 && len==sizeof(smmu));
    return fail==10 ? 0 : (uintptr_t)smmu;
}
static void delay_for_interval(unsigned us,unsigned scale) {
    assert(scale==1000 && ++waits<2010);
    if (us==1000) {
        samples++;
        gmu[0x16220/4]+=19200;
    } else {
        assert(us==10);
        unsigned index=waits-1;
        if (fail && waits>=fail && fail<=8) index=fail-1;
        assert(index<8);
        uint32_t *reg=&cc[offsets[index]/4];
        assert(*reg & (index<2 ? 2u : 1u));
        if (index+1!=fail) *reg &= 0x7fffffff;
    }
}
static void hakios_say(const char *fmt, ...) {
    va_list ap;
    va_start(ap,fmt);
    if (strstr(fmt,"XO ready=")) {
        ready=va_arg(ap,unsigned);
        mismatch=va_arg(ap,unsigned);
    }
    if (strstr(fmt,"GMU reset=")) {
        for (int i=0;i<3;i++) (void)va_arg(ap,unsigned);
        delta=va_arg(ap,unsigned);
    }
    if (strstr(fmt,"SMMU IDR0=")) ids++;
    va_end(ap);
}
#ifdef MANET_PLL_RO
#define MANET_SMMU_PROBE
static struct {bool stable;} manet_guard;
static unsigned calls;
static void manet_smmu_probe(volatile const uint32_t *s,volatile const uint32_t *g,uint32_t a,uint32_t b) {
    assert(s==smmu && g==gmu && a==0x4c017e18 && b==0x40000016);
    calls++;
    manet_guard.stable=true;
}
#endif
#include "manet-a750-xo.h"
int main(void) {
#ifdef MANET_PLL_RO
    gmu[0x16000/4]=1;
    smmu[0x20/4]=0x4c017e18;
    smmu[0x24/4]=0x40000016;
    cc[0x905c/4]=1;
    cc[0x9168/4]=1u<<31;
    uint32_t first[MANET_PLL_COUNT];
    assert(manet_pll_snapshot(cc,gmu,smmu,first,0));
    for (unsigned i=0;i<MANET_PLL_COUNT;i++) {
        unsigned idx=manet_pll_offsets[i]/4;
        cc[idx]=1;
        assert(!manet_pll_snapshot(cc,gmu,smmu,first,1));
        cc[idx]=UINT32_MAX;
        assert(!manet_pll_snapshot(cc,gmu,smmu,first,1));
        cc[idx]=0;
    }
    smmu[0x48/4]=1;
    assert(!manet_pll_snapshot(cc,gmu,smmu,first,1));
    smmu[0x48/4]=0;
    gmu[0x16000/4]=0;
    assert(!manet_pll_snapshot(cc,gmu,smmu,first,1));
    gmu[0x16000/4]=1;
#endif
    for (fail=0;fail<=13;fail++) {
        memset(cc,0,sizeof(cc));
        maps=samples=delta=ids=waits=0;
        ready=mismatch=99;
        cc[0x905c/4]=1;
        cc[0x9168/4]=1u<<31;
        if (fail==11) cc[0x931c/4]=1;
        if (fail==12) cc[0x9168/4]=0;
        if (fail==13) cc[0x905c/4]=0;
        gmu[0x16220/4]=UINT32_MAX-500;
        for (unsigned i=0;i<8;i++) cc[offsets[i]/4]=0x80000020 | (i%2);
        manet_xo_check(cc);
#ifdef MANET_PLL_RO
        assert(calls==1 && manet_guard.stable);
#endif
        assert(maps==((fail==0 || fail==9 || fail==10) ? 2 : 0));
        assert(samples==!fail && ids==!fail && delta==(fail ? 0 : 19200));
        if (fail<=10) {
            assert(ready==(fail && fail<=8 ? fail-1 : 8) && !mismatch);
        } else assert(!waits);
        for (unsigned i=0;i<8;i++) assert((cc[offsets[i]/4]&0x7fffffff)==(0x20 | (i%2)));
    }
}
