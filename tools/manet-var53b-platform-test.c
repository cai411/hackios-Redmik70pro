#define B53_HOST
#define MANET_STAGE_TEST
#include "map-host.c"
#include "ArmSmmu4KStreams.h"
#include "manet-a750-hfi.h"
enum {VM_WIMG_IO=1,VM_WIMG_WCOMB=6,MANET_PRIVATE=1};
static struct {unsigned count,visibility;vm_offset_t *mem;} manet_pool;
static uint32_t bank_words[4096],g[0x37000/4],s[4096],cc[0x9800/4];
static unsigned scenario,aliases,queries;
static vm_offset_t ml_io_map_unmappable(uint64_t pa,size_t size,unsigned flags){
    assert(size==16384);
    if(flags==VM_WIMG_IO){
        assert(pa==0x3dc0000);
        if(scenario==1)return 0;
        aliases++;
        return (uintptr_t)bank_words;
    }
    assert(flags==VM_WIMG_WCOMB && pa==kvtophys(manet_pool.mem[7]));
    if(scenario==2)return 0;
    aliases++;
    return manet_pool.mem[7];
}
static void ml_io_unmap(vm_offset_t base,size_t size){
    assert(size==16384 && aliases && (base==(uintptr_t)bank_words || base==manet_pool.mem[7]));
    aliases--;
}
static void FlushPoC_DcacheRegion(vm_offset_t base,size_t size){
    assert(size==16384 && base==manet_pool.mem[7]);
}
#define SCM_FAST 0x80000000u
#define SCM_64 0x40000000u
#define SCM_SIP 0x02000000u
#define SCM_IS_CALL_AVAILABLE 0x601
#define SCM_ONE_VALUE 1
#define SCM_CALL(s,c) (((s)<<8)|(c))
static int hakios_scm_call(unsigned id,unsigned info,unsigned x,unsigned y,unsigned z,uint64_t *a){
    assert(id==0xc2000601 && info==1 && x==0x02002801 && !y && !z);
    assert(++queries==1 && aliases==1);
    if(scenario==3)bank_words[0x2020/4]^=4096;
    if(scenario==4)g[0x5000/4]++;
    if(scenario==5)s[0x48/4]=1;
    if(scenario==6)bank_words[0x2058/4]=2;
    if(scenario==7)g[0x16000/4]=0;
    if(scenario==8)s[0xc14/4]=2;
    *a=scenario!=9;
    return scenario==10 ? -12 : 0;
}
#include "manet-var53b-platform.h"
static void platform_cases(vm_offset_t *mem){
    manet_pool.count=17;manet_pool.visibility=MANET_PRIVATE;manet_pool.mem=mem;
    assert(manet_hfi_prepare((uint32_t *)mem[7],0x60020000,18));
    uint64_t *root=(uint64_t *)mem[8];
    for(scenario=0;scenario<=18;scenario++){
        queries=0;
        memset(bank_words,0,sizeof(bank_words));memset(s,0,sizeof(s));memset(g,0,sizeof(g));
        cc[0x905c/4]=1;cc[0x9168/4]=1u<<31;cc[0x931c/4]=0x303;cc[0x93f0/4]=0x505;
        s[0]=0x290406;s[8]=0x4c017e18;s[9]=0x40000016;s[10]=0x5511;
        for(unsigned i=0;i<24;i++)s[0xc00/4+i]=0x20000;
        g[0x16000/4]=1;bank_words[0x2000/4]=0x3ddb671e;bank_words[0x2020/4]=4096;
        if(scenario==11)s[0x814/4]=0x80000005;
        if(scenario==12)bank_words[0x2000/4]|=1;
        if(scenario==13)root[0]^=4096;
        if(scenario==14)g[0x16600/4]=1;
        if(scenario==15)g[0x16618/4]=1;
        if(scenario==16)g[0x36200/4]=g[0x36204/4]=0xffffffff;
        if(scenario==17)cc[0x931c/4]=0;
        if(scenario==18)root[2]=3;
        bool success=manet_b53_preflight(cc,g,s);
        assert(success==(scenario==0) && !aliases && manet_hfi_valid((uint32_t *)mem[7]));
        assert(queries==(scenario==0 || (scenario>=3 && scenario<=10)));
        if(scenario==13)root[0]^=4096;
        root[2]=0;
    }
    puts("var53b1: 19 platform cases, no leaked mappings, only SCM availability queried");
}
