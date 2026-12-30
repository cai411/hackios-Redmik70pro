from pathlib import Path
import sys
base=Path(sys.argv[1])
def edit(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
p=base/'manet-var53b5f-test.h'
s=p.read_text()
s=edit(s,'        if(v==1 && f_inj==57)j5_r[4]=0xffffffffu;', '''        if(v==1 && f_inj==57)j5_r[4]=0xffffffffu;
        if(v==1 && f_inj==58)j5_r[257]=1;
        if(v==0 && f_inj==58)j5_r[257]=0;
        if(v==0 && f_inj==59)return;
        if(v==0 && f_inj==60)j5_r[4]&=~(1u<<16);
        if(v==1 && f_inj==61){*r=0;return;}''')
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text()
s=edit(s,'f_inj<=57;f_inj++','f_inj<=61;f_inj++')
s=edit(s,'assert(a.removed==(f_inj!=56 && f_inj!=57','assert(a.removed==(f_inj!=59 && f_inj!=60 && f_inj!=56 && f_inj!=57')
s=edit(s,'        w->latched=0;masked=mask_before;', '''        if(f_inj==58 || f_inj==61)
            assert(a.ack && a.reset && a.drained && a.removed && j5_p[0x1140]==0x101);
        if(f_inj==59 || f_inj==60)
            assert(a.ack && a.reset && !a.drained && !a.removed &&
                j5_p[0x1140]==0x80000001 && g[0x26c1c/4]==(f_inj==59?1:0));
        w->latched=0;masked=mask_before;''')
s=edit(s,'b5n: 58','b5o: 62')
p.write_text(s)
