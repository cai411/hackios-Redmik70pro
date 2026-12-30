#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <assert.h>
#define MANET_CB2_RO 1
static uint32_t s[4096],gmu[0x18000/4],page[4096];
static unsigned scenario,maps;
static char last[256];
#define hakios_say(...) snprintf(last,sizeof(last),__VA_ARGS__)
static uintptr_t ml_io_map(unsigned addr,unsigned size) {
    assert(addr==0x3dc0000 && size==0x4000);
    maps++;
    return scenario==5 ? 0 : (uintptr_t)page;
}
static int PE_parse_boot_argn(const char *name,uint32_t *out,size_t len) {
    assert(!strcmp(name,"manet_cb2_ro") && len==4);
    *out=1;
    return scenario!=1;
}
#include "manet-a750-smmu.h"
int main(void) {
#ifdef MANET_CB2_FIELDS
    for (unsigned bit=0;bit<64;bit++) {
        uint64_t word=UINT64_C(1)<<bit;
        unsigned want=bit<12 ? 1 : bit<36 ? 2 : bit<48 ? 4 : 8;
        assert(manet_ttbr_groups((uint32_t)word,(uint32_t)(word>>32))==want);
    }
    assert(manet_ttbr_groups(0,0)==0);
    assert(manet_ttbr_groups(UINT32_MAX,UINT32_MAX)==15);
    puts("66 TTBR group cases passed");
#endif
    const char *expect[]={"roots_zero=1 changed=0","valid=0","stopped preconditions",
        "stopped preconditions","skipped streams","stopped mapping","stopped state",
        "stopped enabled","stopped fault","roots_zero=0","skipped initial","skipped initial"};
    uint32_t *cb=page+0x2000/4;
    for (scenario=0;scenario<sizeof(expect)/sizeof(*expect);scenario++) {
        maps=0;
        memset(s,0,sizeof(s));
        memset(page,0,sizeof(page));
        gmu[0x16000/4]=scenario!=10;
        s[0]=scenario==2 ? 1 : 0x290406;
        s[0x28/4]=0x5511;
        for (unsigned i=0;i<24;i++) s[0xc00/4+i]=0x20000;
        if (scenario==3) s[0x800/4+21]=0x80010004;
        if (scenario==4) s[0x48/4]=1;
        if (scenario==6) s[0xc00/4+23]=0;
        if (scenario==7) cb[0]=1;
        if (scenario==8) cb[0x58/4]=2;
        if (scenario==9) cb[0x2c/4]=1;
        manet_smmu_probe(s,gmu,scenario==11 ? 0 : 0x4c017e18,0x40000016);
        assert(strstr(last,expect[scenario]));
        assert(maps==(scenario==0 || (scenario>=5 && scenario<=9)));
    }
    puts("12 CB2 probe cases passed");
}
