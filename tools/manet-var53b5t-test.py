from pathlib import Path
import sys
base=Path(sys.argv[1])
def edit(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
p=base/'manet-var53b5f-test.h'
s=p.read_text()
s=edit(s,'    if(r==g+0x26c1c/4){','''    /* Native pre-boot gate: never issue an RSC sleep request. Existing
     * setup wake when initially asleep is distinct and remains checked. */
    if(r==g+0x26c1c/4)assert(v!=1);
    if(r==f_bus)assert(v==0);
    if(f_released && r==s+0xc14/4)assert(v==2);
    if(r==g+0x26c1c/4){''')
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text()
s=edit(s,'if(f_inj==48 || f_inj==49)assert(j5_p[0x1140]==0x101 && !j5_r[340] && a.removed);','if(f_inj==48 || f_inj==49)assert((j5_p[0x1140]&~0x100u)==0x80000001 && j5_r[340]==j5_data[11] && !a.removed);')
s=edit(s,'            assert(a.removed==(f_inj<62 && f_inj!=43 && f_inj!=44 && f_inj!=59 && f_inj!=60 && f_inj!=56 && f_inj!=57 && f_inj!=41 && f_inj!=45 && f_inj!=46 && f_inj!=6 && f_inj!=8 && !(f_inj>=12 && f_inj<=17) && f_inj!=20));','            assert(!a.removed && !a.drained);')
s=edit(s,'''        if(f_inj==58 || f_inj==61)
            assert(a.ack && a.reset && a.drained && a.removed && j5_p[0x1140]==0x101);''','''        if(f_inj==58 || f_inj==61)
            assert(a.ack && a.reset && !a.drained && !a.removed && j5_p[0x1140]==0x80000001);''')
s=edit(s,'g[0x26c1c/4]==(f_inj==59?1:0)','!g[0x26c1c/4]')
s=edit(s,'        w->latched=0;masked=mask_before;','''        assert(!a.drained && !a.removed);
        if(f_released && a.reset && !f_inj)
            assert(a.ack && f_bells==6 && f_bus[0]==0 &&
                s[0xc14/4]==2 && bank_words[0x2000/4]==0x27 && s[0x814/4]==0x80000005 &&
                !g[0x26c1c/4] && !(j5_r[4]&(1u<<16)) && j5_p[0x1140]==0x80000001);
        w->latched=0;masked=mask_before;''')
s=edit(s,'    puts("b5q: 66','    puts("b5t: all partial/fault paths block sleep, drain and removal; positive ACK retains resources");\n    puts("b5q: 66')
p.write_text(s)
