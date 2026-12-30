"""Host-only teardown model for an exclusively owned, disabled CB2."""
from pathlib import Path
import sys
out=Path(sys.argv[1])
p=out/'manet-a750-session.h'
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
edit('bool compare,bool restore','bool compare')
edit('''        if(restore && ((wide ? io->write64(p,off,saved[i]) :
            io->write32(p,off,(uint32_t)saved[i])) || io->barrier(p))) return false;
''','')
edit('b53_context(b,saved,false,false)','b53_context(b,saved,false)')
edit('!b53_context(b,saved,true,false)) return B53_REFUSED;',
     '!b53_context(b,saved,true) || saved[0] || saved[1]) return B53_REFUSED;')
edit('    bool ok=false,bus=false;', '''    /* Keep a distinct expected image. Never replay the power-on CBAR. */
    const ArmSmmu4KContextImage *v=&pr.readback;
    uint64_t parked[10]={v->cba2r,v->cbar,v->tcr2,v->tcr,v->ttbr0,v->ttbr1,
                         v->mair0,v->mair1,saved[8],0};
    bool ok=false,bus=false;''')
edit('''    if(!b53_context(b,saved,true,true) || !b53_context(b,saved,true,false) ||''',
'''    /* Disabled + TLB sync + FAULT are prerequisites to removing both roots.
     * Any uncertainty retains the backing memory, clocks and FAULT route. */
    for(unsigned i=4;i<=5;i++){
        if(!b53_context(b,parked,true) || !b->owns_reset() ||
            io->read32(p,0xc14,&route) || route!=0x20000 ||
            io->read32(p,0x814,&smr) || smr!=0x80000005 ||
            !b->ready() || g[0x16000/4]!=1 ||
            io->write64(p,b53_fields[i],0) || io->barrier(p)) return B53_HOLD;
        parked[i]=0;
    }
    if(!b53_context(b,parked,true) ||''')
edit('!b53_context(b,saved,true,false)) return B53_HOLD;',
     '!b53_context(b,parked,true)) return B53_HOLD;')
p.write_text(s)
p=out/'session-test.c'
s=p.read_text()
edit('static struct b53 b;', '''static int checked_write32(void *ctx,size_t off,uint32_t v){
    if(off==0x1008)assert(v==0x1f300);
    return write32(ctx,off,v);
}
static struct b53 b;''')
edit('read32,read64,write32,write64','read32,read64,checked_write32,write64')
edit('m.reg[CB/4]==0x3ddb671e','!m.reg[CB/4] && m.reg[0x1008/4]==0x1f300')
edit('m.reg[(CB+i)/4]==0x13579bdfu+i','!m.reg[(CB+i)/4]')
edit('    if(s==16) m.reg[CB/4]|=1;', '''    if(s==16) m.reg[CB/4]|=1;
    if(s==28)m.reg[0x1008/4]=0x1f300;
    if(s==29)m.reg[0x1808/4]=1;''')
edit('static unsigned scenario,init_calls,released,doorbells;', '''static unsigned scenario,init_calls,released,doorbells;
static int checked_write64(void *ctx,size_t off,uint64_t v){
    if(b.phase!=B_RESTORE)return write64(ctx,off,v);
    assert(!v && m.reg[ROUTE/4]==FAULT && !m.reg[CB/4] && m.syncs>=2);
    if(scenario==30 && off==CB+0x20)return 0; /* silently dropped */
    if(scenario==31 && off==CB+0x28)return 0;
    int rc=write64(ctx,off,v);
    if(scenario==32 && off==CB+0x20)m.reg[0x1008/4]^=1;
    return rc;
}''')
edit('checked_write32,write64,barrier','checked_write32,checked_write64,barrier')
edit('    printf("var53b6 simulated GET_VALUE=47, 28 scenarios,', '''    for(unsigned s=28;s<=29;s++)assert(attempt(s,0,0)==B53_REFUSED && !m.writes);
    for(unsigned s=30;s<=32;s++){
        assert(attempt(s,0,0)==B53_HOLD && m.reg[ROUTE/4]==FAULT &&
               m.reg[SMR/4]==0x80000005 && !m.reg[CB/4]);
        assert(s==31 || m.reg[(CB+0x2c)/4]);
    }
    printf("var53b6a simulated GET_VALUE=47, 33 scenarios,''')
p.write_text(s)
