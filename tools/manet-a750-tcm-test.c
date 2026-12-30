#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdarg.h>
#define MANET_TCM_HOST
#define NSEC_PER_USEC 1000
#define KERN_SUCCESS 0
#define kmem_alloc(map,ptr,n,flags,tag) alloc_test(ptr,n)
#define kmem_free(map,ptr,n) free_test(ptr,n)
typedef uintptr_t vm_offset_t;
static uint32_t gmu[0x18000/4], backup[8192], before[0x18000/4];
static unsigned scenario, allocations, frees;
static char logbuf[2048];
static void hakios_say(const char *fmt, ...) {
    va_list ap;
    va_start(ap,fmt);
    size_t off=strlen(logbuf);
    vsnprintf(logbuf+off,sizeof(logbuf)-off,fmt,ap);
    va_end(ap);
}
static int PE_parse_boot_argn(const char *key,uint32_t *out,size_t len) {
#ifdef MANET_TCM_TOGETHER
    assert(!strcmp(key,"manet_tcm_all") && len==4);
#elif defined(MANET_TCM_BLOCKS)
    assert(!strcmp(key,"manet_tcm_blocks") && len==4);
#elif defined(MANET_TCM_WORD)
    assert(!strcmp(key,"manet_tcm_word") && len==4);
#else
    assert(!strcmp(key,"manet_tcm_ro") && len==4);
#endif
    *out=scenario==1 ? 2 : 1;
    return scenario!=0;
}
static int alloc_test(uintptr_t *ptr, size_t n) {
    assert(n==sizeof(backup));
    if (scenario==3) return 1;
    allocations++;
    *ptr=(uintptr_t)backup;
    return 0;
}
static void free_test(uintptr_t p,size_t n) {
    assert(p==(uintptr_t)backup && n==sizeof(backup));
    for(unsigned i=0;i<8192;i++) assert(!backup[i]);
    frees++;
}
static void delay_for_interval(unsigned amount,unsigned unit) {
    assert(amount==1000 && unit==1000);
    assert(!memcmp(backup,gmu+0x5000/4,sizeof(backup)));
    if(scenario==4) gmu[0x16000/4]=0;
    if(scenario==5) gmu[0x5000/4]^=1;
    if(scenario==6) gmu[0xd000/4-1]^=1;
    memcpy(before,gmu,sizeof(gmu));
}
#ifdef MANET_TCM_BLOCKS
static unsigned writes;
static void manet_mock_store(volatile uint32_t *p, uint32_t value)
{
    unsigned off=(unsigned)(p-gmu)*4;
    assert(gmu[0x16000/4]==1);
    assert((off>=0x5000 && off<0x51dc) || (off>=0xcf98 && off<0xcfc0) ||
           (off>=0xcfdc && off<0xcff4));
    writes++;
    if (scenario==9 && writes==4) return;
#ifdef MANET_TCM_TOGETHER
    if (scenario==10 && writes==136) return;
    if (scenario==11 && (writes==136 || writes==137)) return;
    if (scenario==15 && writes==135) return;
    if (scenario==8 && (writes==135 || writes==136)) assert(off==0x5000);
#else
    if (scenario==10 && writes==11) return;
    if (scenario==11 && (writes==11 || writes==12)) return;
#endif
    if (scenario==12 && writes==5) gmu[0xcfbc/4]^=1;
    if (scenario==13 && writes==2) gmu[0x9000/4]^=1;
    if (scenario==14 && writes==2) gmu[0x16000/4]=0;
    *p=value;
}
#elif defined(MANET_TCM_WORD)
static unsigned writes;
static void manet_mock_store(volatile uint32_t *p, uint32_t value)
{
    assert(gmu[0x16000/4]==1);
    unsigned index=(unsigned)(p-gmu);
    assert(index==0x51fc/4 || index==0xbffc/4);
    ++writes;
    unsigned restore=value==before[index];
    if (scenario==9 && !restore) return; /* ignored write */
    if (scenario==10 && restore && writes==2) return; /* retry */
    if (scenario==11 && restore) return; /* cannot restore */
    unsigned peer=0x5000/4+((index-0x5000/4)^4096);
    if (scenario==12) gmu[peer]=restore ? before[peer] : value;
    if (scenario==13) gmu[0x5000/4]^=writes==1;
    if (scenario==14) gmu[0x16000/4]=0;
    *p=value;
}
#endif
#include "manet-a750-tcm.h"
int main(void) {
#ifdef MANET_TCM_TOGETHER
    unsigned cases=16;
#elif defined(MANET_TCM_WORD) || defined(MANET_TCM_BLOCKS)
    unsigned cases=15;
#else
    unsigned cases=9;
#endif
    for(scenario=0;scenario<cases;scenario++) {
        memset(gmu,0,sizeof(gmu));
        allocations=frees=0;
        logbuf[0]=0;
        gmu[0x16000/4]=scenario==2 ? 0 : 1;
        if(scenario==7) memset(gmu+0x9000/4,255,0x4000);
        if(scenario>=8) for(unsigned i=0;i<8192;i++) gmu[0x5000/4+i]=i+1;
        memcpy(before,gmu,sizeof(gmu));
        manet_tcm_snapshot(gmu);
#ifdef MANET_TCM_TOGETHER
        const unsigned expected[]={0,0,0,0,0,0,0,0,270,8,271,271,270,270,2,270};
        assert(writes==expected[scenario]);
        writes=0;
        if(scenario==8) assert(strstr(logbuf,"written=135 matched=135 unchanged=8057 restored=135 retries=0 checked=8192 diff=0 reset=1"));
        if(scenario==9) assert(strstr(logbuf,"written=4 matched=0 unchanged=0 restored=4"));
        if(scenario==10) assert(strstr(logbuf,"restored=135 retries=1"));
        if(scenario==11) assert(strstr(logbuf,"restored=134 retries=1 checked=8192 diff=1"));
        if(scenario==12) assert(strstr(logbuf,"matched=134 unchanged=8057"));
        if(scenario==13) assert(strstr(logbuf,"unchanged=8056") && strstr(logbuf,"diff=1"));
        if(scenario==14) assert(strstr(logbuf,"reset=0"));
        if(scenario==15) assert(strstr(logbuf,"written=135 matched=0 unchanged=0 restored=135"));
#elif defined(MANET_TCM_BLOCKS)
        const unsigned expected[]={0,0,0,0,0,0,0,0,270,8,271,21,20,20,2};
        if (writes!=expected[scenario]) fprintf(stderr,"case=%u writes=%u\n%s",scenario,writes,logbuf);
        assert(writes==expected[scenario]);
        writes=0;
        if(scenario==8) assert(strstr(logbuf,"n=2 written=119 matched=119 restored=119 retries=0 checked=8192 diff=0 reset=1"));
        if(scenario==9) assert(strstr(logbuf,"written=4 matched=3 restored=4"));
        if(scenario==10) assert(strstr(logbuf,"restored=10 retries=1"));
        if(scenario==11) assert(strstr(logbuf,"restored=9 retries=1"));
        if(scenario==12) assert(strstr(logbuf,"matched=9 restored=10"));
        if(scenario==13) assert(strstr(logbuf,"checked=8192 diff=1"));
        if(scenario==14) assert(strstr(logbuf,"reset=0"));
#elif defined(MANET_TCM_WORD)
        const unsigned expected[]={0,0,0,0,0,0,0,0,4,2,5,3,2,2,1};
        if (writes!=expected[scenario]) fprintf(stderr,"case=%u writes=%u\n%s",scenario,writes,logbuf);
        assert(writes==expected[scenario]);
        writes=0;
        if(scenario==8) assert(strstr(logbuf,"word bank=1 match=1 peer=1 restored=1 tries=1 checked=8192 diff=0 reset=1"));
        if(scenario==9) assert(strstr(logbuf,"match=0 peer=1 restored=1"));
        if(scenario==10) assert(strstr(logbuf,"restored=1 tries=2"));
        if(scenario==11) assert(strstr(logbuf,"restored=0 tries=2"));
        if(scenario==12) assert(strstr(logbuf,"peer=0"));
        if(scenario==13) assert(strstr(logbuf,"checked=8192 diff=1"));
        if(scenario==14) assert(strstr(logbuf,"reset=0"));
#endif
        int modified=scenario==11 || scenario==13 || scenario==14;
        assert((memcmp(before,gmu,sizeof(gmu))!=0)==modified);
        assert(allocations==(scenario>=4) && allocations==frees);
        if(scenario<2) assert(!logbuf[0]);
        if(scenario==2) assert(strstr(logbuf,"skipped reset"));
        if(scenario==3) assert(strstr(logbuf,"allocation failed"));
        if(scenario==4) assert(strstr(logbuf,"reset-changed read=8192 compared=0"));
        if(scenario==5 || scenario==6) assert(strstr(logbuf,"status=changed") && strstr(logbuf,"diff=1"));
        if(scenario>=7) assert(strstr(logbuf,"status=stable read=8192 compared=8192 freed=1"));
        if(scenario==7) assert(strstr(logbuf,"bank=0 zero=4096") && strstr(logbuf,"bank=1 zero=0 ones=4096"));
    }
    printf("%u TCM cases passed\n",cases);
}
