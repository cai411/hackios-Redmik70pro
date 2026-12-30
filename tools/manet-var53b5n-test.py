from pathlib import Path
import sys
base=Path(sys.argv[1])
def edit(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
p=base/'manet-var53b5f-test.h'
s=p.read_text()
s=edit(s,'        if(v==1 && f_inj!=41)j5_r[4]|=1u<<16;', '''        if(v==1 && f_inj!=41)j5_r[4]|=1u<<16;
        if(v==1 && f_inj==56)j5_r[257]=1;
        if(v==1 && f_inj==57)j5_r[4]=0xffffffffu;''')
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text()
s=edit(s,'f_inj<=55;f_inj++','f_inj<=57;f_inj++')
s=edit(s,'if(f_inj>=52)assert','if(f_inj>=52 && f_inj<=55)assert')
s=edit(s,'|| f_inj>=51)assert','|| (f_inj>=51 && f_inj<=55))assert')
s=edit(s,'assert(a.removed==(f_inj!=41','assert(a.removed==(f_inj!=56 && f_inj!=57 && f_inj!=41')
s=edit(s,'        w->latched=0;masked=mask_before;', '''        if(f_inj==56 || f_inj==57)
            assert(a.ack && a.reset && !a.drained && !a.removed &&
                j5_p[0x1140]==0x80000001 && !g[0x26c1c/4]);
        w->latched=0;masked=mask_before;''')
s=edit(s,'b5m: 56','b5n: 58')
p.write_text(s)
