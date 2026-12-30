"""Stage b6b after the checked b6a model, only in the new host directory."""
from pathlib import Path
import sys
out=Path(sys.argv[1])
p=out/'manet-a750-session.h'
s=p.read_text()
a=s.index('static bool b53_query(')
b=s.index('static enum b53_result b53_run(',a)
p.write_text(s[:a]+Path(__file__).with_name('manet-var53b6b-query.h').read_text()+'\n'+s[b:])
p=out/'session-test.c'
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
edit('    if(b.phase==B_QUERY && regs[0x16650/4]){','''    if(b.phase==B_HFI && scenario==33)rings[1237]=0x10030c;
    if(b.phase==B_QUERY && !doorbells && !rings[17] && scenario==34)rings[213]^=1;
    if(b.phase==B_QUERY && doorbells && scenario==35)rings[29]=8;
    if(b.phase==B_QUERY && regs[0x16650/4]){''')
edit('        rings[29]=scenario==14 ? 1024 : 4;','''        rings[29]=scenario==14 ? 1024 : 4;
        if(scenario==36)regs[0x16070/4]=0;
        if(scenario==37)regs[0x16600/4]=0;
        if(scenario==38)regs[0x16618/4]=0;
        if(scenario==39)rings[1236]^=0x10000;
        if(scenario==40)rings[1236]^=0x100;
        if(scenario==41)rings[16]=0;''')
edit('    printf("var53b6a simulated GET_VALUE=47, 33 scenarios,','''    for(unsigned s=33;s<=41;s++){
        assert(attempt(s,0,0)==B53_ABORTED && b.failed==B_QUERY);
        assert(!b.value && !rings[28] && doorbells==(s>=35));
    }
    printf("var53b6b simulated GET_VALUE=47, 42 scenarios,''')
p.write_text(s)
