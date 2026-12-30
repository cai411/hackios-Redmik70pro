/* var52p, userspace model only. No device I/O. Each trial owns a fresh
 * simulated machine. HOLD means only discarding the model ends the trial. */
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include "ArmSmmu4KStreams.h"
#if defined(NDEBUG) || defined(KERNEL)
#error Host test requires active assertions
#endif

enum { CB=0x22000, SMR=0x814, ROUTE=0xc14, FAULT=0x20000, BANK=2, ASID=2 };
enum outcome { REFUSED, HOLD, RESTORED };
enum fault { NORMAL, BUSY, OVERLAP, OTHER_ROUTE, GLOBAL, LOCAL, TIMEOUT,
             LOST_RESET, LOST_LEASE, STALE_ROOT, NOT_DRAINED, BAD_RESTORE,
             FOREIGN_ROUTE, ACTIVE_FAULT, NO_HANDLER, NO_CLEAN, UNSTABLE };
/* Configuration only. TLB commands are events, FSR is write-one-to-clear. */
static const unsigned image[] = {
    0x1808,0x1008,CB+0x10,CB+0x30,CB+0x20,CB+0x28,CB+0x38,CB+0x3c,CB+4,CB
};
enum { NREG=sizeof(image)/sizeof(image[0]) };
struct model {
#ifdef MANET_RESTORE_CHECK
    unsigned reject, restore_attempts, root_attempts;
    bool silent;
#endif
    uint32_t reg[0x40000/4];
    unsigned calls,writes,fail_at,after,hit,syncs,polls;
    bool write_failed;
    bool lease,reset,handler,clean,drained,restoring;
    enum fault fault;
};
static struct model m;
static bool allowed(void) {
    return m.lease && m.reset && m.handler && m.clean;
}
static bool fail(void) {
    if (++m.calls!=m.fail_at) return false;
    ++m.hit;
    return true;
}
static int read32(void *ctx,size_t off,uint32_t *v) {
    assert(ctx==&m && !(off&3) && off<sizeof(m.reg));
    if (fail()) return -1;
    *v=m.reg[off/4];
    if (off==CB+0x7f4) {
        m.polls++;
        *v=m.fault==TIMEOUT;
    }
    return 0;
}
static int read64(void *ctx,size_t off,uint64_t *v) {
    assert(ctx==&m && (off==CB+0x20 || off==CB+0x28));
    if (fail()) return -1;
    memcpy(v,&m.reg[off/4],8);
    return 0;
}
static int write32(void *ctx,size_t off,uint32_t v) {
    assert(ctx==&m && allowed());
    bool field=false;
    for (unsigned i=0;i<NREG;i++) field |= image[i]==off;
    assert(off!=CB+0x20 && off!=CB+0x28);
    assert(field || off==SMR || off==ROUTE || off==CB+0x58 ||
           off==CB+0x610 || off==CB+0x7f0);
    if (field && off!=CB) assert(!(m.reg[CB/4]&1));
    if (off==CB && !(v&1)) assert(m.reg[ROUTE/4]==FAULT);
    if (off==ROUTE && v!=FAULT) assert(v==BANK && (m.reg[CB/4]&1));
    if (off==SMR && !v) assert(m.reg[ROUTE/4]==FAULT);
    if (m.restoring) assert(m.drained && m.syncs>=2 && !(m.reg[CB/4]&1));
    ++m.writes;
    bool error=fail();
    if (error) m.write_failed=true;
    if (error && !m.after) return -1;
#ifdef MANET_RESTORE_CHECK
    if (m.restoring && field && ++m.restore_attempts==m.reject) {
        if (!m.silent) return -1;
        /* A successful bus return is not evidence the value stuck. */
        m.reg[off/4]=v^2u;
        return 0;
    }
#endif
    if (off==CB+0x610) assert(v==ASID);
    else if (off==CB+0x7f0) ++m.syncs;
    else if (off==CB+0x58) m.reg[off/4]&=~v;
    else m.reg[off/4]=v;
    return error ? -1 : 0;
}
static int write64(void *ctx,size_t off,uint64_t v) {
    assert(ctx==&m && allowed() && !(m.reg[CB/4]&1));
    assert(off==CB+0x20 || off==CB+0x28);
    if (m.restoring) assert(m.drained && m.syncs>=2);
    ++m.writes;
    bool error=fail();
    if (error) m.write_failed=true;
    if (error && !m.after) return -1;
    if (m.restoring && m.fault==BAD_RESTORE) v^=4096;
#ifdef MANET_RESTORE_CHECK
    if (m.restoring) {
        ++m.root_attempts;
        if (++m.restore_attempts==m.reject) {
            if (!m.silent) return -1;
            v^=4096;
        }
    }
#endif
    memcpy(&m.reg[off/4],&v,8);
    return error ? -1 : 0;
}
static int barrier(void *ctx) {
    assert(ctx==&m);
    return fail() ? -1 : 0;
}
static int snapshot(uint64_t *values) {
    for (unsigned i=0;i<NREG;i++) {
        unsigned off=image[i];
        if (off==CB+0x20 || off==CB+0x28) {
            if (read64(&m,off,&values[i])) return -1;
        } else {
            uint32_t v;
            if (read32(&m,off,&v)) return -1;
            values[i]=v;
        }
    }
    return 0;
}
static enum outcome trial(const ArmSmmu4KContextConfig *c) {
    const ArmSmmu4KIo io={.cookie=&m,.register_bytes=sizeof(m.reg),.read32=read32,
        .read64=read64,.write32=write32,.write64=write64,.barrier=barrier};
    const ArmSmmu4KStream stream={.slot=5,.sid=5};
    ArmSmmu4KStreamState state={0};
    ArmSmmu4KStreamResult sr;
    ArmSmmu4KProgramResult pr;
    uint64_t saved[NREG],check[NREG];
    uint32_t smr,route,fsr;
    if (!allowed() || ArmSmmu4KCheckFaultedStreams(&io,&stream,1,BANK,&sr) ||
        read32(&m,SMR,&smr) || smr || read32(&m,ROUTE,&route) || route!=FAULT ||
        read32(&m,CB+0x58,&fsr) || fsr || snapshot(saved) || (saved[NREG-1]&1)) return REFUSED;
    if (m.fault==UNSTABLE) m.reg[(CB+0x20)/4]^=4096;
    if (snapshot(check) || memcmp(saved,check,sizeof(saved))) return REFUSED;
    if (ArmSmmu4KProgramDisabledContext(&io,BANK,c,8,&pr))
        return m.writes ? HOLD : REFUSED;
    if (!pr.enabled || !pr.tlb_synchronized || !pr.readback_valid ||
        ArmSmmu4KAttachStreams(&io,&state,&stream,1,BANK,c,&sr)) return HOLD;
    if (m.fault==LOST_RESET) m.reset=false;
    if (m.fault==LOST_LEASE) m.lease=false;
    if (m.fault==ACTIVE_FAULT) m.reg[(CB+0x58)/4]=2;
    if (m.fault==FOREIGN_ROUTE) m.reg[ROUTE/4]=3;
    if (!allowed() || ArmSmmu4KObserveStreams(&io,&state,c,&sr)) return HOLD;
    if (ArmSmmu4KFaultStreams(&io,&state,&sr) || sr.streams_faulted!=1) return HOLD;
    /* Acknowledgement is synthetic. A real drain cannot be inferred from FAULT. */
    m.drained=m.fault!=NOT_DRAINED;
    if (!m.drained) return HOLD;
    if (m.fault==STALE_ROOT) m.reg[(CB+0x20)/4]^=4096;
    if (ArmSmmu4KDisableOwnedContext(&io,BANK,c,8,&pr) || !pr.disabled_verified ||
        !pr.tlb_synchronized || pr.must_retain_tables) return HOLD;
    m.restoring=true;
    /* Restore format before roots, disabled control last, route stays FAULT. */
    for (unsigned i=0;i<NREG;i++) {
        unsigned off=image[i];
        if (off==CB+0x20 || off==CB+0x28) {
            if (write64(&m,off,saved[i])) return HOLD;
        } else if (write32(&m,off,(uint32_t)saved[i])) return HOLD;
#ifdef MANET_RESTORE_CHECK
        /* A failed format restore must stop before writing either old root. */
        if (barrier(&m)) return HOLD;
        if (off==CB+0x20 || off==CB+0x28) {
            uint64_t back;
            if (read64(&m,off,&back) || back!=saved[i]) return HOLD;
        } else {
            uint32_t back;
            if (read32(&m,off,&back) || back!=saved[i]) return HOLD;
        }
#endif
    }
    uint32_t now;
    if (barrier(&m) || snapshot(check) || memcmp(saved,check,sizeof(saved)) ||
        read32(&m,CB+0x58,&fsr) || fsr || read32(&m,ROUTE,&now) || now!=route ||
        write32(&m,SMR,smr) || barrier(&m) || read32(&m,SMR,&now) || now!=smr ||
        ArmSmmu4KCheckFaultedStreams(&io,&stream,1,BANK,&sr)) return HOLD;
    return RESTORED;
}

static void init(enum fault f,bool leased) {
    memset(&m,0,sizeof(m));
    m.fault=f;
    m.lease=leased;
    m.reset=true;
    m.handler=f!=NO_HANDLER;
    m.clean=f!=NO_CLEAN;
    m.reg[0]=0x290406;
    m.reg[0x20/4]=0x4c017e18;
    m.reg[0x24/4]=0x40000016;
    m.reg[0x28/4]=0x5511;
    for (unsigned i=0;i<24;i++) m.reg[0xc00/4+i]=FAULT;
    m.reg[CB/4]=0x3ddf671e;
    /* Synthetic canaries. var52o recorded only group presence, not TTBRs. */
    for (unsigned i=0x20;i<=0x2c;i+=4) m.reg[(CB+i)/4]=0x13579bdfu+i;
    if (f==BUSY) m.reg[CB/4]|=1;
    if (f==GLOBAL) m.reg[0x48/4]=1;
    if (f==LOCAL) m.reg[(CB+0x58)/4]=2;
    if (f==OVERLAP) m.reg[0x800/4+7]=0x80010004;
    if (f==OTHER_ROUTE) {
        m.reg[0x800/4+7]=0x80000007;
        m.reg[0xc00/4+7]=BANK;
    }
}

void manet_lifecycle_test(const ArmSmmu4KConfig *cfg,const ArmSmmu4KResult *result) {
    const ArmSmmu4KContextConfig c={.lower=cfg,.lower_tables=result,
        .id0=0x4c017e18,.id2=0x5511,.asid=ASID,.coherent_walk=1};
    init(NORMAL,false);
    assert(trial(&c)==REFUSED && !m.writes);
    puts("No ownership: refused with zero simulated writes");
#ifdef MANET_RESTORE_CHECK
    for (unsigned step=1;step<=NREG;step++) {
        for (unsigned silent=0;silent<=1;silent++) {
            init(NORMAL,true);
            m.reject=step;
            m.silent=silent;
            assert(trial(&c)==HOLD);
            assert(m.restore_attempts==step && m.reg[ROUTE/4]==FAULT);
            assert(!(m.reg[CB/4]&1));
            if (step<=4) assert(!m.root_attempts);
        }
    }
    printf("Restore rejection/mismatch cases=%u, no root replay after format errors\n",2u*NREG);
#endif
    init(NORMAL,true);
    static uint32_t before[sizeof(m.reg)/4];
    memcpy(before,m.reg,sizeof(before));
    assert(trial(&c)==RESTORED && !memcmp(before,m.reg,sizeof(before)));
    unsigned calls=m.calls, writes=m.writes;
    printf("Synthetic lease: restored, callbacks=%u writes=%u syncs=%u\n",calls,m.writes,m.syncs);
    for (enum fault f=BUSY;f<=UNSTABLE;f++) {
        init(f,true);
        enum outcome outcome=trial(&c);
        bool refuse=f<=LOCAL || f>=NO_HANDLER;
        assert(outcome==(refuse ? REFUSED : HOLD));
        assert((m.writes==0)==refuse);
        if (f==TIMEOUT) assert(m.polls==16);
        if (f==STALE_ROOT || f==FOREIGN_ROUTE || f==LOST_LEASE || f==LOST_RESET)
            assert(!m.restoring);
    }
    printf("Named negative cases=%u\n",(unsigned)UNSTABLE);
    unsigned refused=0,held=0,late=0,release_errors=0;
    for (unsigned i=1;i<=calls;i++) {
        for (unsigned after=0;after<2;after++) {
            init(NORMAL,true);
            m.fail_at=i;
            m.after=after;
            enum outcome outcome=trial(&c);
            assert(m.hit==1);
            release_errors+=outcome==RESTORED;
            if (outcome==REFUSED) { assert(!m.writes); refused++; }
            if (outcome==HOLD) { assert(m.writes); held++; }
            if (!m.write_failed) break;
            assert(outcome==HOLD);
            late+=after;
        }
    }
    assert(!release_errors && late==writes && refused+held==calls+writes);
    printf("Injected errors=%u refused=%u held=%u including after-write errors=%u false releases=%u\n",
           refused+held,refused,held,late,release_errors);
}
