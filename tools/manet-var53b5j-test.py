from pathlib import Path
import sys
base=Path(sys.argv[1])
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
p=base/'manet-var53b5f-test.h'
s='static uint32_t j5_r[16384],j5_p[16384];\n'+p.read_text()
edit('    if(r==f_bus){','''    if(r==j5_r+4){*r=(*r&(1u<<16))|v;return;}
    if(r==g+0x26c1c/4){
        assert(g[0x16000/4]==1 && j5_p[0x1140]==0x80000001);
        if(v==2 && f_inj!=40){g[0x26c20/4]=2;j5_r[4]&=~(1u<<16);}
        if(v==1 && f_inj!=41)j5_r[4]|=1u<<16;
    }
    if(r==j5_r+340 && f_inj==42)return;
    if(r==f_bus){''')
edit('        if(f_bells){','''        if(f_bells>=3){
            unsigned tx=f_bells==3?216:220,rx=4*f_bells;
            uint32_t *cmd=h+212+tx,*msg=h+1236+rx;
            assert(f_bells<=4 && h[16]==tx && h[17]==tx+4 && h[28]==rx && h[29]==rx);
            if(f_bells==3)assert(cmd[0]==0x40040b && cmd[1]==1 && cmd[2]==1 && !cmd[3]);
            else assert(cmd[0]==0x50020e && !cmd[1] && cmd[2]==0xfafafafa && cmd[3]==0xfafafafa);
            ++f_bells;
            h[16]=h[17];msg[0]=0x10300|(cmd[0]&255);msg[1]=cmd[0];h[29]=rx+4;
            if((f_inj==43 && tx==216) || (f_inj==44 && tx==220))msg[2]=1;
            if(f_inj==45 && tx==216)g[0x16340/4]=0;
            if(f_inj==46 && tx==220)j5_p[0x1148]=1;
            return;
        }
        if(f_bells){''')
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text()
edit('f_inj<=37','f_inj<=47')
edit('        f5_execute(&a,v);','''        memset(j5_r,0,sizeof(j5_r));memset(j5_p,0,sizeof(j5_p));
        g[0x16340/4]=1;
        if(f_inj==38)j5_r[257]=1;
        if(f_inj==39)j5_p[0x1140]=0xf;
        if(f_inj==40 || f_inj==47)j5_r[4]=1u<<16;
        f5_execute(&a,v);''')
edit('|| f_inj==21 || f_inj==22','|| f_inj==21 || f_inj==22 || (f_inj>=38 && f_inj<=40) || f_inj==42')
edit('assert(a.value==47 && h[28]==4+n*4);','''assert(a.value==47);
                if(n<2)assert(h[28]==4+n*4);''')
edit('if(n==2)assert(f_bells==3 && h[16]==216 && h[17]==216 && h[29]==12);','''if(n==2){
                    if(f_inj==43)assert(f_bells==4 && h[28]==12);
                    else if(f_inj==45)assert(f_bells==4 && h[28]==16);
                    else assert(f_bells==5 && h[16]==224 && h[17]==224 && h[29]==20 && h[28]==(f_inj==44?16:20));
                }''')
edit('a.removed==(f_inj!=6','a.removed==(f_inj!=41 && f_inj!=45 && f_inj!=46 && f_inj!=6')
edit('b5i: 38','b5j: 48')
p.write_text(s)
