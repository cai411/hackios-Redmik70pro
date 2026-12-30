/* Host-only fault injection for the same code included in var52g. */
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#include <stdarg.h>
#define MANET_MAP_HOST
typedef uintptr_t vm_offset_t;
typedef size_t vm_size_t;
#define PAGE_SIZE 16384u
#define round_page(s) (((s)+16383u)&~16383u)
#define KERN_SUCCESS 0
#define kmem_alloc(map,p,s,flags,tag) allocate(p,s)
#define kmem_free(map,p,s) release(p,s)
static struct {const char *name;} board={"manet"};
#define hakios_board() (&board)
static struct { uintptr_t base; size_t size; unsigned start; } pool[17];
static unsigned mode,timeout,fail,live,pages,bad;
static char result[200];
static int PE_parse_boot_argn(const char *arg,uint32_t *ptr,size_t len)
{
    assert(len==4);
    *ptr=!strcmp(arg,"manet_map") ? mode : !strcmp(arg,"manet_cb2_ro") ? 1 : timeout;
    return *ptr!=0;
}
static void hakios_say(const char *fmt, ...)
{
    va_list ap;
    va_start(ap,fmt);
    vsnprintf(result,sizeof(result),fmt,ap);
    va_end(ap);
}
static int allocate(uintptr_t *ptr,size_t size)
{
    if (live+1==fail) return 1;
    assert(live<17 && size%PAGE_SIZE==0);
    *ptr=(uintptr_t)aligned_alloc(PAGE_SIZE,size);
    assert(*ptr);
    memset((void *)*ptr,0,size);
    pool[live].base=*ptr;
    pool[live].size=size;
    pool[live++].start=pages;
    pages+=size/PAGE_SIZE;
    return 0;
}
static void release(uintptr_t p,size_t s)
{
    assert(live);
    --live;
    assert(pool[live].base==p && pool[live].size==s);
    free((void *)p);
}
static uint64_t kvtophys(uintptr_t p)
{
    for (unsigned i=0;i<live;i++) {
        size_t off=p-pool[i].base;
        if (off>=pool[i].size) continue;
        unsigned index=pool[i].start+off/PAGE_SIZE;
        if (index==2 && bad==1) return 1ULL<<36;
        if (index==2 && bad==2) index=0;
        if (bad==3 && off==4096) return 0;
        if (bad==4 && index==7) return 0;
        return (1ULL<<32)+index*32768+off%PAGE_SIZE;
    }
    abort();
}
#ifdef MANET_STAGE_TEST
#ifdef MANET_COMPARE_4K
static void compare_4k(vm_offset_t *mem);
#endif
static void manet_test_inject(vm_offset_t *mem)
{
    static const unsigned slot[]={16,0,16,16,0,16,7};
    static const unsigned offset[]={475,77807,0x7f98,0x7ff3,77808,0x7f97,81919};
    if (bad>=5 && bad<12) ((uint8_t *)mem[slot[bad-5]])[offset[bad-5]]^=1;
}
#endif
#ifdef MANET_RESOURCE_TEST
static void manet_resource_probe(void);
#endif
#ifdef MANET_GUARD_TEST
static uint32_t mock_global[4096],mock_cb[4096],mock_gmu[0x18000/4];
static unsigned flushes;
#ifdef MANET_GBIF_RO
#include "manet-a750-guard.h"
static uint32_t gbif[4096];
static unsigned gbif_maps;
#ifdef MANET_GBIF_TIMED
#define NSEC_PER_USEC 1000
static void delay_for_interval(unsigned us, unsigned scale) {
    assert(scale==1000);
    mock_gmu[0x16200/4]+=us*96/5;
    if (us!=500) return;
    if (bad==21) mock_gmu[0x16000/4]=0;
    if (bad==22) gbif[0x3118/4]^=2;
    if (bad==23) mock_cb[0x2058/4]=1;
    if (bad==24) mock_global[0x48/4]=1;
}
#endif
#endif
static uintptr_t ml_io_map(unsigned addr,unsigned bytes) {
#ifdef MANET_GBIF_RO
    if (addr==0x3d0c000) {
        assert(bytes==0x4000 && manet_guard.passes==1);
        gbif_maps++;
        gbif[0x3114/4]=bad==19 ? UINT32_MAX : 0;
        gbif[0x3118/4]=bad==20 ? UINT32_MAX : 0;
        return bad==18 ? 0 : (uintptr_t)gbif;
    }
#endif
    assert(addr==0x3dc0000 && bytes==0x4000);
    return (uintptr_t)mock_cb;
}
static void FlushPoC_DcacheRegion(uintptr_t addr,size_t bytes) {
    static const unsigned order[]={0,1,2,3,4,5,6,7,13,12,11,10,9,8};
    static const unsigned units[]={19,27,19,37,1,1,16,18,1,1,1,1,1,1};
    assert(flushes<14 && live==17);
    unsigned slot=order[flushes++];
    assert(addr==pool[slot].base && bytes==4096*units[slot] && bytes<=pool[slot].size);
}
#include "manet-a750-smmu.h"
static enum manet_drain poll_test(void *ctx) {
    unsigned *remaining=ctx;
    if (*remaining==99) manet_guard.bank_fault=2;
    return --*remaining ? MANET_PENDING : MANET_COMPLETE;
}
/* Host-only contract for a possible two-port backend. Snapshot freshness
 * must be established outside this model. No register access is implied. */
struct drain_sample {
    unsigned epoch;
    bool owned,blocked,reset,ack,fresh;
    uint64_t outstanding[2];
};
struct drain_fixture {
    unsigned epoch,next,quiet;
    struct drain_sample samples[4];
};
static enum manet_drain poll_ports(void *ctx) {
    struct drain_fixture *f=ctx;
    if (f->next>=4) return MANET_ABORT;
    struct drain_sample *s=&f->samples[f->next++];
    if (!s->owned || !s->blocked || !s->reset || s->epoch!=f->epoch || !s->fresh)
        return MANET_ABORT;
    if (!s->ack || s->outstanding[0] || s->outstanding[1]) f->quiet=0;
    else f->quiet++;
    return f->quiet>=2 ? MANET_COMPLETE : MANET_PENDING;
}
static void test_ports(void) {
    for (unsigned test=0;test<10;test++) {
        struct drain_fixture f={.epoch=4};
        for (unsigned j=0;j<4;j++)
            f.samples[j]=(struct drain_sample){4,true,true,true,true,true,{0,0}};
        struct drain_sample *middle=&f.samples[1];
        switch (test) {
        case 0: middle->owned=false; break;
        case 1: middle->blocked=false; break;
        case 2: middle->reset=false; break;
        case 3: middle->epoch=3; break;
        case 4: middle->fresh=false; break;
        case 5: middle->ack=false; break;
        case 6: middle->outstanding[0]=1; break;
        case 7: middle->outstanding[1]=UINT64_C(1)<<63; break;
        case 8: middle->outstanding[0]=1; break;
        case 9: break;
        }
        enum manet_drain expected=test<5 ? MANET_ABORT : test<8 ? MANET_PENDING : MANET_COMPLETE;
        assert(manet_wait_drain(poll_ports,&f,test==8 ? 4 : 3)==expected);
    }
    puts("10 synthetic dual-port drain cases passed (no device backend)");
}
static void test_drain(void) {
    assert(manet_claim_probe() && !manet_claim_probe());
    test_ports();
    unsigned left=3;
    assert(manet_wait_drain(NULL,NULL,8)==MANET_UNAVAILABLE);
    assert(manet_wait_drain(poll_test,&left,0)==MANET_ABORT);
    assert(manet_wait_drain(poll_test,&left,65)==MANET_ABORT && left==3);
    assert(manet_wait_drain(poll_test,&left,2)==MANET_PENDING && left==1);
    assert(manet_wait_drain(poll_test,&left,1)==MANET_COMPLETE && !left);
    left=99;
    assert(manet_wait_drain(poll_test,&left,2)==MANET_ABORT && left==98);
    assert(manet_wait_drain(poll_test,&left,2)==MANET_ABORT && left==98);
    manet_drop_probe();
    puts("Probe exclusion and bounded drain tests passed");
}
#endif
#include "manet-a750-map.h"
#ifdef MANET_RESOURCE_TEST
static unsigned probe_calls;
static void manet_resource_probe(void)
{
    assert(live==17 && pages==48 && manet_pool.count==17);
    assert(manet_pool.visibility==MANET_PRIVATE);
    probe_calls++;
    manet_a750_init();
    assert(strstr(result,"pool busy") && live==17);
#ifdef MANET_GUARD_TEST
    assert(flushes==14 && manet_probe_busy);
    flushes=0;
    mock_gmu[0x16000/4]=1;
    mock_global[0]=0x290406;
    mock_global[0x28/4]=0x5511;
    for (unsigned i=0;i<24;i++) mock_global[0xc00/4+i]=0x20000;
    mock_global[0x48/4]=bad==15;
    mock_cb[0x2058/4]=bad==16 ? 2 : 0;
    mock_cb[0x2000/4]=bad==17;
    manet_smmu_probe(mock_global,mock_gmu,0x4c017e18,0x40000016);
    if (bad==15 || bad==16) {
        uint32_t zero=0;
        assert(manet_poll_fault(&zero,false)==(bad==15 ? 1u : 2u));
    }
#endif
    if (bad==12) ((uint8_t *)manet_pool.mem[16])[32767]^=1;
    if (bad==13) manet_pool.visibility=MANET_EXPOSED;
    if (bad==14) pool[1].start++;
}

static void test_release_gate(void)
{
    assert(!live && manet_pool.visibility==MANET_EMPTY);
    for (unsigned state=MANET_PRIVATE;state<=MANET_HOLD;state++) {
        for (unsigned mask=0;mask<=128;mask++) {
            pages=0;
            struct manet_resources r={.visibility=state,.count=1,.proofs=mask};
            assert(!allocate(&r.mem[0],round_page(manet_units[0]*4096u)));
            bool safe=(state==MANET_PRIVATE && mask==0) ||
                      (state==MANET_REVOKED && mask==127);
            assert(manet_release_pool(&r)==(unsigned)safe);
            assert(manet_release_pool(&r)==0);
            if (safe) {
                assert(!live && !r.count && !r.mem[0] && r.visibility==MANET_EMPTY);
            } else {
                assert(live==1 && r.count==1 && r.mem[0]==pool[0].base && r.visibility==MANET_HOLD);
                /* Destroy host fixture only. No production path clears HOLD. */
                release(pool[0].base,pool[0].size);
            }
        }
    }
    puts("516 release policies passed, including repeat cleanup");
}
#endif
#ifdef MANET_COMPARE_4K
#include "ArmSmmu4K.h"
#include "ArmSmmu4KContext.h"
#ifdef MANET_SMMU_LIFECYCLE
void manet_lifecycle_test(const ArmSmmu4KConfig *,const ArmSmmu4KResult *);
#endif
/* Compare leaf encodings, not table addresses. The reference builder requires
 * a contiguous pool while manet owns six separate table allocations. */
static void compare_4k(vm_offset_t *mem)
{
    ArmSmmu4KConfig cfg={32,36,0x20000000,138};
    ArmSmmu4KRange ranges[138];
    ArmSmmu4KResult result;
    uint64_t tables[6*512];
    unsigned count=0;
    for (unsigned i=0;i<8;i++) for (unsigned j=0;j<manet_units[i];j++) {
        assert(count<138);
        ranges[count++]=(ArmSmmu4KRange){manet_va[i]+4096*j,
            kvtophys(mem[i]+4096*j),4096,ArmSmmu4KRead|ArmSmmu4KWrite|
            ArmSmmu4KPrivileged|ArmSmmu4KExecute,i<4,2};
    }
    assert(count==138);
#ifdef MANET_CB2_RO
    for (unsigned i=0;i<count;i++)
        ranges[i].permissions=ArmSmmu4KRead|ArmSmmu4KPrivileged|
            (i<19 ? ArmSmmu4KExecute : ArmSmmu4KWrite);
#endif
    assert(ArmSmmu4KBuild(&cfg,ranges,count,tables,6,&result)==ArmSmmu4KSuccess);
    assert(result.start_level==1 && result.leaf_pages==138 && result.table_pages==6);
    for (unsigned i=0;i<count;i++) {
        uint32_t va=ranges[i].iova;
        uint64_t *table=tables;
        for (unsigned shift=30;shift>12;shift-=9) {
            uint64_t desc=table[(va>>shift)&511];
            uint64_t offset=(desc&~4095ULL)-cfg.table_physical;
            assert(offset<sizeof(tables));
            table=tables+offset/8;
        }
        uint64_t *leaf=((uint64_t **)mem[15])[va>>21];
        assert(table[(va>>12)&511]==leaf[(va>>12)&511]);
    }
#ifdef MANET_CB2_RO
    puts("ArmSmmu4K matched 138/138 private leaves (19 RX, 119 RW/XN)");
#ifdef MANET_SMMU_LIFECYCLE
    manet_lifecycle_test(&cfg,&result);
#endif
#else
    puts("ArmSmmu4K matched 138/138 mock leaves (privileged RWX model only)");
#endif
    /* Alternative host model: only the 77808-byte firmware window can
     * execute. No assumption that all A750 reservations are data at runtime. */
    for (unsigned i=19;i<count;i++) ranges[i].permissions=ArmSmmu4KRead|ArmSmmu4KWrite;
    assert(ArmSmmu4KBuild(&cfg,ranges,count,tables,6,&result)==ArmSmmu4KSuccess);
    unsigned nx=0, exec=0;
    for (unsigned i=0;i<6*512;i++) {
        if (!(tables[i] & (1u<<10))) continue;
        if ((tables[i]>>53 & 3)==3) nx++;
        else if (!(tables[i]>>53 & 3)) exec++;
    }
    assert(nx==119 && exec==19);
    ArmSmmu4KContextConfig c={.lower=&cfg,.lower_tables=&result,.id0=0x4c017e18,
        .id2=0x5511,.coherent_walk=1};
    ArmSmmu4KContextImage image;
    assert(ArmSmmu4KEncodeContext(&c,&image)==ArmSmmu4KSuccess);
    assert(image.ttbr0==cfg.table_physical && image.mair0==0xff44);
    assert(ArmSmmu4KValidateContextReadback(&c,&image)==ArmSmmu4KSuccess);
    image.ttbr0^=4096;
    assert(ArmSmmu4KValidateContextReadback(&c,&image)!=ArmSmmu4KSuccess);
    c.id2&=~(1u<<12);
    assert(ArmSmmu4KEncodeContext(&c,&image)==ArmSmmu4KUnsupported);
    puts("Host-only alternative: 19 executable, 119 NX, context checks passed");
}
#endif
static void check(const char *expected)
{
    result[0]=0;
    pages=0;
    manet_a750_init();
    assert(!live);
    if (expected) assert(strstr(result,expected));
    else assert(!result[0] && !pages);
}
int main(void)
{
    timeout=45;
    check(NULL);
    mode=1;
    board.name="other"; check(NULL);
    board.name="manet";
    timeout=0; check(NULL);
    timeout=121; check(NULL);
    timeout=45;
    for (fail=1;fail<=17;fail++) check("status=alloc ");
    fail=0;
    bad=1; check("status=pa-range ");
    bad=2; check("status=alias ");
    bad=3; check("status=layout ");
    bad=4; check("status=pa-range ");
#ifdef MANET_STAGE_TEST
    for (bad=5;bad<12;bad++) check("status=stage ");
    uint8_t copy[sizeof(manet_gmu_file)];
    memcpy(copy,manet_gmu_file,sizeof(copy));
    assert(!manet_stage_gmu(NULL,copy,sizeof(copy)-1));
    unsigned offsets[]={4,176,672,78548};
    for (unsigned i=0;i<4;i++) {
        copy[offsets[i]]^=1;
        assert(!manet_stage_gmu(NULL,copy,sizeof(copy)));
        copy[offsets[i]]^=1;
    }
    puts("12 additional staging cases passed");
#endif
    bad=0; check("status=pass alloc=17 pages16=48 mapped=138 checked=138 descriptors=143 freed=17");
#ifdef MANET_RESOURCE_TEST
    assert(probe_calls==1);
    test_release_gate();
#ifdef MANET_GUARD_TEST
    test_drain();
    for (bad=15;bad<=17;bad++) check("status=guard ");
    assert(probe_calls==4 && !manet_probe_busy);
#ifdef MANET_GBIF_RO
    assert(gbif_maps==1);
    for (bad=18;bad<=20;bad++) check("status=guard ");
    assert(gbif_maps==4 && !manet_probe_busy);
#ifdef MANET_GBIF_TIMED
    for (bad=21;bad<=24;bad++) check("status=guard ");
    assert(gbif_maps==8 && !manet_probe_busy);
    puts("Timed GBIF: reset loss, ACK change, bank and global faults refused");
#endif
    puts("GBIF: prior fault, active CB, mapping failure and all-ones rejected");
#endif
    probe_calls=1;
    puts("Sticky global fault, CB fault and enabled CB refused");
#endif
    bad=12; check("status=pool ");
    bad=14; check("status=pool ");
    bad=13; pages=0; manet_a750_init();
    assert(strstr(result,"freed=0") && live==17 && manet_pool.count==17);
    assert(manet_pool.visibility==MANET_HOLD);
    manet_a750_init();
    assert(strstr(result,"pool busy") && live==17 && probe_calls==4);
    assert(!manet_release_pool(&manet_pool) && live==17);
    while (live) release(pool[live-1].base,pool[live-1].size);
    puts("26 base cases plus corruption, PA drift, HOLD and reentry passed");
#else
    printf("26 cases passed\n%s",result);
#endif
}
