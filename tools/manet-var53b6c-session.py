"""Stage only in the independent host harness after the b6b generation."""
from pathlib import Path
import sys
out=Path(sys.argv[1])
p=out/'manet-a750-session.h'
s=p.read_text()
def edit(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
edit('route!=0x20000 || io->write32(p,0x814,0) ||','''route!=0x20000 ||
        io->read32(p,0x814,&smr) || smr!=0x80000005 ||
        !b->ready() || !b->owns_reset() || g[0x16000/4]!=1 ||
        io->write32(p,0x814,0) ||''')
edit('!b53_context(b,parked,true)) return B53_HOLD;', '''!b53_context(b,parked,true) ||
        io->read32(p,0xc14,&route) || route!=0x20000 ||
        io->read32(p,0x814,&smr) || smr || !b->ready() || !b->owns_reset() ||
        g[0x16000/4]!=1) return B53_HOLD;''')
p.write_text(s)
p=out/'session-test.c'
s=p.read_text()
edit('    if(scenario==32 && off==CB+0x20)m.reg[0x1008/4]^=1;', '''    if(scenario==32 && off==CB+0x20)m.reg[0x1008/4]^=1;
    if(off==CB+0x28){
        if(scenario==42)m.reg[SMR/4]=0x80000007;
        if(scenario==43)m.reg[ROUTE/4]=3;
        if(scenario==44)m.handler=false;
        if(scenario==45)m.lease=false;
        if(scenario==46)regs[0x16000/4]=0;
    }''')
edit('static bool undo(void){assert(init_calls==1);return scenario!=12;}', '''static bool undo(void){
    assert(init_calls==1);
    if(scenario==47)m.reg[SMR/4]=0x80000007;
    if(scenario==48)m.reg[ROUTE/4]=3;
    return scenario!=12;
}''')
edit('    printf("var53b6b simulated GET_VALUE=47, 42 scenarios,','''    for(unsigned s=42;s<=48;s++){
        assert(attempt(s,0,0)==B53_HOLD);
        if(s==42 || s==47)assert(m.reg[SMR/4]==0x80000007);
        if(s==43 || s==48)assert(m.reg[ROUTE/4]==3);
        if(s>=43 && s<=46)assert(m.reg[SMR/4]==0x80000005);
    }
    printf("var53b6c simulated GET_VALUE=47, 49 scenarios,''')
p.write_text(s)
