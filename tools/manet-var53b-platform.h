/* var53b1. Read-only GPU preflight. Only ordinary private queue RAM is
 * modified. No way to reach a context write, SCM init or CM3 release here. */
#ifndef B53_HOST
#include <vm/memory_types.h>
#include "scm.h"
#include "ArmSmmu4KContext.inc"
#include "ArmSmmu4KProgram.inc"
#include "ArmSmmu4KStreams.inc"
#endif
struct b53_ro {
    volatile const uint32_t *global,*cb,*gmu,*cc;
    unsigned reads,denied;
    uint32_t faults;
};
static bool b53_guard(struct b53_ro *p)
{
    p->faults|=p->global[0x48/4]|p->cb[0x58/4];
    return !p->faults && p->gmu[0x16000/4]==1 && !(p->cb[0]&1) &&
        (p->cc[0x905c/4]&1) && (p->cc[0x9168/4]>>31) &&
        p->cc[0x931c/4]==0x303 && p->cc[0x93f0/4]==0x505;
}
static int b53_ro32(void *cookie,size_t off,uint32_t *v)
{
    struct b53_ro *p=cookie;
    if(!v || (off&3) || !(off==0 || off==0x20 || off==0x48 ||
        (off>=0x800 && off<0x860) || (off>=0xc00 && off<0xc60))) return -1;
    *v=p->global[off/4];
    p->reads++;
    return 0;
}
static int b53_denied(void *cookie,size_t off,uint32_t v)
{
    (void)off; (void)v;
    ((struct b53_ro *)cookie)->denied++;
    return -1;
}
static int b53_fence(void *cookie)
{
    (void)cookie;
#ifndef B53_HOST
    __asm__ volatile("dsb sy" ::: "memory");
#endif
    return 0;
}
static bool b53_routes(struct b53_ro *p,uint64_t *saved,bool compare)
{
    const ArmSmmu4KIo io={.cookie=p,.register_bytes=0x4000,.read32=b53_ro32,
        .write32=b53_denied,.barrier=b53_fence};
    ArmSmmu4KStreamResult sr;
    const ArmSmmu4KStream stream={.slot=5,.sid=5};
    if(!b53_guard(p) || p->global[0x20/4]!=0x4c017e18 ||
        p->global[0x24/4]!=0x40000016 || p->global[0x28/4]!=0x5511 ||
        ArmSmmu4KCheckFaultedStreams(&io,&stream,1,2,&sr) ||
        sr.streams_verified!=1 || p->denied) return false;
    for(unsigned i=0;i<24;i++)
        if(p->global[0x800/4+i] || p->global[0xc00/4+i]!=0x20000) return false;
    const volatile uint32_t *c=p->cb;
    uint64_t values[]={p->global[0x1808/4],p->global[0x1008/4],
        c[4],c[12],*(volatile const uint64_t *)(c+8),
        *(volatile const uint64_t *)(c+10),c[14],c[15],c[1],c[0]};
    for(unsigned i=0;i<10;i++){
        if(compare && saved[i]!=values[i]) return false;
        saved[i]=values[i];
    }
    return b53_guard(p);
}
/* Re-walk the actual discontiguous tables. Validate all descriptors before
 * using them. No translation address is sent to the device or the log. */
static bool b53_walk(const vm_offset_t *m)
{
    uint64_t pa=kvtophys(m[8]);
    if(!pa || pa>>36 || (pa&4095)) return false;
    ArmSmmu4KConfig cfg={32,36,pa,138};
    ArmSmmu4KResult layout={pa,0xff44,6,138,1,0};
    ArmSmmu4KContextConfig ctx={.lower=&cfg,.lower_tables=&layout,.id0=0x4c017e18,
        .id2=0x5511,.asid=2,.coherent_walk=1};
    ArmSmmu4KContextImage image;
    if(ArmSmmu4KEncodeContext(&ctx,&image) || image.ttbr0!=(pa|(2ULL<<48))) return false;
    unsigned n=0,links=0;
    for(unsigned t=8;t<14;t++){
        uint64_t phys=kvtophys(m[t]);
        if(!phys || phys>>36 || (phys&4095)) return false;
        for(unsigned k=0;k<512;k++) links+=((volatile const uint64_t *)m[t])[k]!=0;
    }
    for(unsigned i=0;i<8;i++) for(unsigned j=0;j<manet_units[i];j++){
        unsigned va=manet_va[i]+4096*j;
        unsigned mid=9+(va>>30);
        if(mid>10 || ((volatile const uint64_t *)m[8])[va>>30]!=(kvtophys(m[mid])|3)) return false;
        uint64_t desc=((volatile const uint64_t *)m[mid])[(va>>21)&511];
        unsigned t=11;
        while(t<14 && desc!=(kvtophys(m[t])|3)) t++;
        uint64_t dst=kvtophys(m[i]+j*4096);
        uint64_t attrs=(i<4 ? 0xe07u : 0xe03u) | (i ? (3ULL<<53) : 128);
        if(t==14 || !dst || dst>>36 || (dst&4095) ||
            ((volatile const uint64_t *)m[t])[(va>>12)&511]!=(dst|attrs)) return false;
        n++;
    }
    return links==143 && n==138;
}
/* Queue headers + command + message end at byte 9040. Never scan the
 * entire HFI area through this single 16K alias. */
static bool b53_queue_page(vm_offset_t base)
{
    uint64_t pa=kvtophys(base);
    if(!pa || (pa&16383) || pa>>36 || !manet_hfi_valid((const volatile uint32_t *)base)) return false;
    for(unsigned i=1;i<4;i++) if(kvtophys(base+i*4096)!=pa+i*4096) return false;
    FlushPoC_DcacheRegion(base,16384);
    b53_fence(NULL);
    vm_offset_t alias=ml_io_map_unmappable(pa,16384,VM_WIMG_WCOMB);
    if(!alias) return false;
    volatile uint32_t *h=(volatile uint32_t *)alias;
    bool ok=true;
    for(unsigned i=0;i<17;i++)
        if(h[6+12*i]!=1 || h[7+12*i]!=0x60020350u+4096*i ||
            h[9+12*i]!=1024 || h[16+12*i] || h[17+12*i]) ok=false;
    if(ok && !h[212] && !h[1236]){
        h[212]=0x10030c; h[1236]=0x1040c;
        b53_fence(NULL);
        ok=h[212]==0x10030c && h[1236]==0x1040c;
        h[212]=0; h[1236]=0;
        b53_fence(NULL);
        ok=ok && !h[212] && !h[1236];
    }else ok=false;
    ml_io_unmap(alias,16384);
    FlushPoC_DcacheRegion(base,16384);
    b53_fence(NULL);
    return ok && manet_hfi_valid((const volatile uint32_t *)base);
}
static uint32_t b53_backup[8192];
static bool manet_b53_preflight(volatile const uint32_t *cc,volatile const uint32_t *g,
    volatile const uint32_t *s)
{
    if(manet_pool.count!=17 || manet_pool.visibility!=MANET_PRIVATE) return false;
    hakios_say("manet-gpu: b1 begin published=0\n");
    vm_offset_t bank=ml_io_map_unmappable(0x3dc0000,0x4000,VM_WIMG_IO);
    if(!bank) return false;
    struct b53_ro p={.global=s,.cb=(volatile const uint32_t *)(bank+0x2000),.gmu=g,.cc=cc};
    uint64_t saved[10]={0},answer=0;
    bool ok=false;
    if(!b53_routes(&p,saved,false) || !b53_walk(manet_pool.mem)) goto done;
    hakios_say("manet-gpu: b1 routes=24 leaves=138 roots_nonzero=%u lease=0\n",
        (unsigned)!!(saved[4]|saved[5]));
    if(!b53_queue_page(manet_pool.mem[7]) || !b53_guard(&p)) goto done;
    hakios_say("manet-gpu: b1 hfi_page=16384 queues=17 cmd_msg=1 restored=1\n");
    for(unsigned i=0;i<8192;i++) b53_backup[i]=g[0x5000/4+i];
    if(!b53_guard(&p)) goto done;
    hakios_say("manet-gpu: b1 reading HFI and counter seed\n");
    uint32_t fw=g[0x16070/4],ctrl=g[0x16618/4],status=g[0x16600/4];
    uint32_t lo=g[0x36200/4],hi=g[0x36204/4];
    hakios_say("manet-gpu: b1 fw=%#x ctrl=%#x status=%#x seed_valid=%u\n",
        fw,ctrl,status,(unsigned)((lo&hi)!=0xffffffffu));
    if(!b53_guard(&p) || ctrl || (status&1) || fw==0xffffffffu || (lo&hi)==0xffffffffu) goto done;
    hakios_say("manet-gpu: b1 SCM availability only\n");
    int rc=hakios_scm_call(SCM_FAST|SCM_64|SCM_SIP|SCM_IS_CALL_AVAILABLE,
        SCM_ONE_VALUE,SCM_SIP|SCM_CALL(0x28,1),0,0,&answer);
    hakios_say("manet-gpu: b1 SCM status=%d available=%u init=0\n",rc,(unsigned)!!answer);
    if(!b53_routes(&p,saved,true)) goto done;
    for(unsigned i=0;i<8192;i++) if(b53_backup[i]!=g[0x5000/4+i]) goto done;
    ok=!rc && answer && b53_guard(&p) && b53_walk(manet_pool.mem);
done:
    hakios_say("manet-gpu: b1 end ok=%u reads=%u denied=%u fault=%#x published=0 released_cm3=0\n",
        (unsigned)ok,p.reads,p.denied,p.faults);
    ml_io_unmap(bank,0x4000);
    return ok;
}
