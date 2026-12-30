from pathlib import Path
import sys
base=Path(sys.argv[1])
def edit(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
p=base/'manet-var53b5f-test.h'
s=p.read_text()
s=edit(s,'''            unsigned tx=f_bells==3?216:220,rx=4*f_bells;
            uint32_t *cmd=h+212+tx,*msg=h+1236+rx;
            assert(f_bells<=4 && h[16]==tx && h[17]==tx+4 && h[28]==rx && h[29]==rx);
            if(f_bells==3)assert(cmd[0]==0x40040b && cmd[1]==1 && cmd[2]==1 && !cmd[3]);
            else assert(cmd[0]==0x50020e && !cmd[1] && cmd[2]==0xfafafafa && cmd[3]==0xfafafafa);
            ++f_bells;
            h[16]=h[17];msg[0]=0x10300|(cmd[0]&255);msg[1]=cmd[0];h[29]=rx+4;
            if((f_inj==43 && tx==216) || (f_inj==44 && tx==220))msg[2]=1;
            if(f_inj==45 && tx==216)g[0x16340/4]=0;
            if(f_inj==46 && tx==220)j5_p[0x1148]=1;''','''            unsigned tx=216+4*(f_bells-3),rx=4*f_bells;
            uint32_t *cmd=h+212+tx,*msg=h+1236+rx;
            assert(f_bells<=5 && h[16]==tx && h[17]==tx+4 && h[28]==rx && h[29]==rx);
            if(f_bells==3)assert(cmd[0]==0x40040b && cmd[1]==9 && cmd[2]==1 && cmd[3]==0x1680);
            else if(f_bells==4)assert(cmd[0]==0x50040b && cmd[1]==1 && cmd[2]==1 && !cmd[3]);
            else assert(cmd[0]==0x60020e && !cmd[1] && cmd[2]==0xfafafafa && cmd[3]==0xfafafafa);
            ++f_bells;
            if(f_inj==65 && tx==216)return;
            h[16]=h[17];msg[0]=0x10300|(cmd[0]&255);msg[1]=cmd[0];h[29]=rx+4;
            if((f_inj==43 && tx==220) || (f_inj==44 && tx==224) || (f_inj==62 && tx==216))msg[2]=1;
            if(f_inj==63 && tx==216)msg[1]^=1;
            if((f_inj==45 && tx==220) || (f_inj==64 && tx==216))g[0x16340/4]=0;
            if(f_inj==46 && tx==224)j5_p[0x1148]=1;''')
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text()
s=edit(s,'f_inj<=61;f_inj++','f_inj<=65;f_inj++')
s=edit(s,'''                    if(f_inj==43)assert(f_bells==4 && h[28]==12);
                    else if(f_inj==45)assert(f_bells==4 && h[28]==16);
                    else assert(f_bells==5 && h[16]==224 && h[17]==224 && h[29]==20 && h[28]==(f_inj==44?16:20));''','''                    if(f_inj==62 || f_inj==63 || f_inj==65)assert(f_bells==4 && h[28]==12);
                    else if(f_inj==64)assert(f_bells==4 && h[28]==16);
                    else if(f_inj==43)assert(f_bells==5 && h[28]==16);
                    else if(f_inj==45)assert(f_bells==5 && h[28]==20);
                    else assert(f_bells==6 && h[16]==228 && h[17]==228 && h[29]==24 && h[28]==(f_inj==44?20:24));''')
s=edit(s,'assert(a.removed==(f_inj!=59','assert(a.removed==(f_inj<62 && f_inj!=43 && f_inj!=44 && f_inj!=59')
s=edit(s,'        w->latched=0;masked=mask_before;', '''        if(f_inj>=62 || f_inj==43 || f_inj==44 || f_inj==45)
            assert(a.ack && a.reset && !a.removed && !a.drained && !g[0x26c1c/4] && !(j5_r[4]&(1u<<16)));
        w->latched=0;masked=mask_before;''')
s=edit(s,'b5o: 62','b5q: 66')
p.write_text(s)
