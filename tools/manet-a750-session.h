/* var53b. One probe under the var53a working clocks. Caller holds an
 * exclusive bank/ASID/SID lease and owns the fault handler for its duration.
 * HOLD forbids tearing down mappings, freeing pages or lowering clocks. */
#include "ArmSmmu4KStreams.h"
enum b53_result { B53_REFUSED, B53_HOLD, B53_ABORTED, B53_ACK };
enum b53_phase { B_CHECK, B_PUBLISH, B_INIT, B_TCM, B_CONFIG, B_UNHALT,
    B_RELEASE, B_READY, B_HFI, B_QUERY, B_RESET, B_DRAIN, B_UNMAP, B_RESTORE, B_DONE };
struct b53 {
    ArmSmmu4KIo io;
    ArmSmmu4KContextConfig ctx;
    /* ready must continuously check ownership, fault service, fault flags,
     * clock/GX state and shared memory coherency. No fallback to cached HFI. */
    bool (*ready)(void);
    bool (*scm)(uint32_t,uint32_t,uint64_t *);
    bool (*undo_scm)(void);
    void (*wait100us)(void);
    void (*sync)(void);
    volatile uint32_t *gmu,*halt,*hfi;
    const uint32_t *firmware;
    uint32_t *backup;
    uint64_t ticks;
    enum b53_phase phase,failed;
    uint32_t value;
};
static const unsigned b53_fields[]={0x1808,0x1008,0x22010,0x22030,
    0x22020,0x22028,0x22038,0x2203c,0x22004,0x22000};
static bool b53_context(struct b53 *b,uint64_t *saved,bool compare,bool restore)
{
    ArmSmmu4KIo *io=&b->io;
    void *p=io->cookie;
    for(unsigned i=0;i<10;i++){
        unsigned off=b53_fields[i];
        bool wide=i==4 || i==5;
        if(!b->ready() || b->gmu[0x16000/4]!=1) return false;
        if(restore && ((wide ? io->write64(p,off,saved[i]) :
            io->write32(p,off,(uint32_t)saved[i])) || io->barrier(p))) return false;
        uint64_t val=0;
        if(wide){
            if(io->read64(p,off,&val)) return false;
        }else{
            uint32_t v;
            if(io->read32(p,off,&v)) return false;
            val=v;
        }
        if(compare && val!=saved[i]) return false;
        saved[i]=val;
    }
    return !(saved[9]&1);
}
static bool b53_poll(struct b53 *b,volatile uint32_t *reg,uint32_t mask,uint32_t want)
{
    for(unsigned i=0;i<5000;i++){
        if(!b->ready()) return false;
        uint32_t v=*reg;
        if(v==0xffffffffu) return false;
        if((v&mask)==want) return true;
        b->wait100us();
    }
    return false;
}
static bool b53_set(struct b53 *b,volatile uint32_t *reg,uint32_t val)
{
    if(!b->ready()) return false;
    *reg=val;
    b->sync();
    return *reg==val;
}
static bool b53_query(struct b53 *b)
{
    volatile uint32_t *h=b->hfi,*cmd=h+6,*msg=h+18,*tx=h+212,*rx=tx+1024;
    const uint32_t req=0x10030c;
    if(!b->ready() || cmd[10] || cmd[11] || msg[10] || msg[11]) return false;
    tx[0]=req; tx[1]=125; tx[2]=0; tx[3]=0xfafafafa;
    b->sync();
    cmd[11]=4;
    b->sync();
    b->gmu[0x16650/4]=1;
    b->sync();
    for(unsigned i=0;i<5000;i++){
        if(!b->ready() || (b->gmu[0x16070/4]&0xe00)) return false;
        unsigned w=msg[11];
        if(w){
            b->sync();
            if(w!=4 || msg[10] || cmd[10]!=4 || cmd[11]!=4 ||
                (rx[0]&0xfff00)!=0x10400 || rx[1]!=req || rx[3]) return false;
            b->value=rx[2];
            b->sync();
            msg[10]=4;
            b->sync();
            return b->ready();
        }
        b->wait100us();
    }
    return false;
}
static enum b53_result b53_run(struct b53 *b)
{
    if(!b) return B53_REFUSED;
    b->phase=B_CHECK; b->failed=B_CHECK; b->value=0;
    ArmSmmu4KIo *io=&b->io;
    void *p=io->cookie;
    const ArmSmmu4KStream stream={.slot=5,.sid=5};
    ArmSmmu4KStreamState state={0};
    ArmSmmu4KStreamResult sr;
    ArmSmmu4KProgramResult pr;
    uint64_t saved[10],answer=0;
    uint32_t smr,route;
    if(!b->ready || !b->ready() || !b->undo_scm || !b->scm || !b->sync ||
        !b->wait100us || !b->hfi || !b->firmware || !b->backup || !b->gmu ||
        !b->halt || !b->ticks || !io->read32 || !io->read64 || !io->write32 ||
        !io->write64 || !io->barrier || b->ctx.asid!=2 || !b->ctx.lower_tables ||
        b->ctx.lower_tables->leaf_pages!=138 || !manet_hfi_valid(b->hfi) ||
        b->halt[0]!=8 || b->halt[1]!=3 || b->gmu[0x16000/4]!=1 ||
        !b->scm(0xc2000601,0x02002801,&answer) || !answer ||
        ArmSmmu4KCheckFaultedStreams(io,&stream,1,2,&sr) ||
        io->read32(p,0x814,&smr) || smr || io->read32(p,0xc14,&route) ||
        route!=0x20000 || !b53_context(b,saved,false,false) ||
        !b53_context(b,saved,true,false)) return B53_REFUSED;
    volatile uint32_t *g=b->gmu,*ram=g+0x5000/4;
    const unsigned off[]={0x36200,0x36204,0x163c4,0x163c0,0x16070,0x16004,
        0x16614,0x16610,0x26c44,0x160b4,0x16738,0x1673c,0x16734,0x1503c,
        0x15000,0x15004,0x1664c,0x26c18,0x16618};
    const uint32_t cfg[]={(uint32_t)b->ticks,(uint32_t)(b->ticks>>32),
        1,1,0,2,0x60020000,1,0x80c808a0,0x4052,0,0x07090100,
        0x6000200f,1,1,1,0xffffffff,0xffffffff,0};
    uint32_t old[sizeof(cfg)/sizeof(*cfg)];
    for(unsigned i=0;i<8192;i++) b->backup[i]=ram[i];
    for(unsigned i=0;i<sizeof(old)/sizeof(*old);i++) old[i]=g[off[i]/4];
    if(old[18] || (g[0x16600/4]&1) || !b->ready() || g[0x16000/4]!=1)
        return B53_REFUSED;
    b->phase=B_PUBLISH;
    if(ArmSmmu4KProgramDisabledContext(io,2,&b->ctx,1024,&pr) ||
        !pr.enabled || !pr.readback_valid || !pr.tlb_synchronized ||
        ArmSmmu4KAttachStreams(io,&state,&stream,1,2,&b->ctx,&sr) ||
        ArmSmmu4KObserveStreams(io,&state,&b->ctx,&sr)) return B53_HOLD;
    bool ok=false,bus=false;
    unsigned used=0;
    b->phase=B_INIT;
    if(!b->ready() || !b->scm(0x42002801,9,&answer)) return B53_HOLD;
    b->phase=B_TCM;
    for(unsigned k=8192;k--;){
        if(k>=119 && !(k>=8166 && k<8176) && !(k>=8183 && k<8189)) continue;
        if(g[0x16000/4]!=1 || !b53_set(b,ram+k,b->firmware[k])) goto stop;
    }
    b->phase=B_CONFIG;
    while(used<sizeof(old)/sizeof(*old)){
        unsigned i=used++;
        if(g[0x16000/4]!=1 || !b53_set(b,g+off[i]/4,cfg[i])) goto stop;
    }
    b->phase=B_UNHALT;
    bus=true;
    if(!b53_set(b,b->halt,0) || !b53_poll(b,b->halt+1,3,0)) goto stop;
    b->phase=B_RELEASE;
    if(ArmSmmu4KObserveStreams(io,&state,&b->ctx,&sr) ||
        g[0x16000/4]!=1 || (g[0x16070/4]&0xfff) || (g[0x16600/4]&1) ||
        !b53_set(b,g+0x16000/4,0)) goto stop;
    b->phase=B_READY;
    if(!b53_poll(b,g+0x16070/4,0xfff,0x100)) goto stop;
    b->phase=B_HFI;
    if((g[0x16600/4]&1) || !b53_set(b,g+0x16618/4,1) ||
        !b53_poll(b,g+0x16600/4,1,1)) goto stop;
    b->phase=B_QUERY;
    ok=b53_query(b);
stop:
    b->failed=ok ? B_DONE : b->phase;
    b->phase=B_RESET;
    if(!b53_set(b,g+0x16000/4,1)) return B53_HOLD;
    b->phase=B_DRAIN;
    if(bus){
        /* Never take an ACK already high as evidence of new work. */
        if(*b->halt || (b->halt[1]&3) || !b53_set(b,b->halt,1) ||
            !b53_poll(b,b->halt+1,3,1) || !b53_set(b,b->halt,3) ||
            !b53_poll(b,b->halt+1,3,3)) return B53_HOLD;
    }
    b->phase=B_UNMAP;
    if(!b->ready() || g[0x16000/4]!=1 || ArmSmmu4KObserveStreams(io,&state,&b->ctx,&sr) ||
        ArmSmmu4KFaultStreams(io,&state,&sr) || sr.streams_faulted!=1 ||
        ArmSmmu4KDisableOwnedContext(io,2,&b->ctx,1024,&pr) ||
        !pr.disabled_verified || !pr.tlb_synchronized || pr.must_retain_tables)
        return B53_HOLD;
    b->phase=B_RESTORE;
    if(!b53_context(b,saved,true,true) || !b53_context(b,saved,true,false) ||
        io->read32(p,0xc14,&route) || route!=0x20000 || io->write32(p,0x814,0) ||
        io->barrier(p) || io->read32(p,0x814,&smr) || smr ||
        ArmSmmu4KCheckFaultedStreams(io,&stream,1,2,&sr)) return B53_HOLD;
    while(used){
        unsigned i=--used;
        if(!b53_set(b,g+off[i]/4,old[i])) return B53_HOLD;
    }
    for(unsigned k=0;k<8192;k++)
        if(g[0x16000/4]!=1 || (ram[k]!=b->backup[k] &&
            !b53_set(b,ram+k,b->backup[k]))) return B53_HOLD;
    if(!b->undo_scm() || (bus && !b53_set(b,b->halt,8)) ||
        *b->halt!=8 || !b53_poll(b,b->halt+1,3,3) || !b->ready() ||
        g[0x16000/4]!=1 || !b53_context(b,saved,true,false)) return B53_HOLD;
    b->phase=B_DONE;
    return ok ? B53_ACK : B53_ABORTED;
}
