#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define MANET_UPDATE_HOST
#define NSEC_PER_USEC 1000
#define hakios_say printf
static uint32_t cc[0x9800/4],gmu[0x18000/4],smmu[4096];
static unsigned calls,waits,bad;
static volatile uint32_t *pending;
static void manet_xo_write(volatile uint32_t *reg,uint32_t mask,uint32_t bits)
{
    assert(calls<2 && reg==cc+(calls?0x9318:0x93ec)/4);
    assert(*reg==2 && mask==1 && bits==1);
    calls++;
    pending=reg;
    if (!bad) return;
    *reg=3;
}
static void delay_for_interval(unsigned us,unsigned scale)
{
    assert(us==1 && scale==1000 && ++waits<=501);
    if ((bad==2 && calls==1) || (bad==3 && calls==2)) return;
    *pending=2;
    if (bad==4) gmu[0x16000/4]=0;
    if (bad==5) smmu[0x48/4]=1;
    if (bad==6) cc[0x931c/4]=1;
    if (bad==7) *pending=0;
}
#include "manet-a750-update.h"
int main(void)
{
    static const unsigned fields[]={0x9108,0x9168,0x905c,0x1000,0x1004,0x1018,
                                    0x9318,0x931c,0x93ec,0x93f0,0x942c};
    for (bad=0;bad<19;bad++) {
        memset(cc,0,sizeof(cc));
        cc[0x1000/4]=0x100; cc[0x9168/4]=1u<<31; cc[0x905c/4]=1;
        cc[0x9318/4]=cc[0x93ec/4]=2; cc[0x942c/4]=1;
        gmu[0x16000/4]=1; smmu[0x48/4]=calls=waits=0;
        if (bad>=8) {
            unsigned off=fields[bad-8];
            cc[off/4]^=off==0x9168?1u<<31:off==0x1018?1u<<25:1;
        }
        assert(manet_update_xo(cc,gmu,smmu)==(bad<2));
        assert(calls==(bad>=8?0:bad<2||bad==3?2:1));
        if (bad==2 || bad==3) assert(waits==499+calls);
    }
    puts("19 XO cases passed");
}
