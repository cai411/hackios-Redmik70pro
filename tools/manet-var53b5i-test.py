from pathlib import Path
import sys
out=Path(sys.argv[1])
p=out/'manet-var53b5f-test.h'
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
edit('f_inj==14 && v==3','f_inj==14 && v==2')
edit('if(f_inj==23 && v==0)', 'if((f_inj==23 || f_inj==37) && v==0)')
edit('        ++f_released;', '''        ++f_released;
        g[0xcff0/4]=f_inj==29?1:0x20060001;''')
edit('        assert(f_released && h[17]==4', '''        if(f_bells){
            unsigned id=f_bells==1?15:3,tx=id==15?4:56,rx=id==15?4:8,len=id==15?52:160;
            uint32_t *cmd=h+212+tx,*msg=h+1236+rx;
            assert(f_bells<=2 && h[17]==tx+len && h[16]==tx && h[28]==rx && h[29]==rx);
            assert(cmd[0]==(((f_bells+1)<<20)|(len<<8)|id));
            if(id==15){
                assert(cmd[3]==13 && cmd[4]==3 && cmd[7]==0 && cmd[10]==231000 &&
                       cmd[43]==903000 && cmd[49]==260000 && cmd[51]==625000);
                assert(cmd[8]==0x340201 && cmd[41]==0x180070c && cmd[48]==0x400202);
            }else{
                assert(cmd[1]==10 && cmd[5]==7 && cmd[24]==0x50004 && cmd[26]==0x50068);
                assert(cmd[32]==0x40000000 && cmd[82]==0x60000000 && cmd[90]==0x60000004);
            }
            f_bells++;
            if(f_inj==30 || (f_inj==31 && id==3))return;
            h[16]=h[17];msg[0]=0x10300|id;msg[1]=cmd[0];msg[2]=0;h[29]=rx+4;
            if(f_inj==32)msg[1]^=1;
            if(f_inj==33)msg[2]=1;
            if(f_inj==34)h[29]=1024;
            if(f_inj==35)msg[0]=0x10200;
            if(f_inj==36 && id==3)msg[2]=1;
            return;
        }
        assert(f_released && h[17]==4''')
p.write_text(s)
p=out/'manet-var53b5f-cases.h'
s=p.read_text()
edit('f_inj<=25','f_inj<=37')
edit(' && f_bells==a.hfi',' && (f_bells>0)==a.hfi')
edit('            if(a.ack)assert(a.value==47 && h[28]==4);','''            if(a.ack){
                unsigned n=(f_inj>=26 && f_inj<=36)?(f_inj==31 || f_inj==36?1:0):2;
                assert(a.value==47 && h[28]==4+n*4);
                if(n==2)assert(f_bells==3 && h[16]==216 && h[17]==216 && h[29]==12);
                if(f_inj>=26 && f_inj<=29)assert(f_bells==1);
            }''')
edit('b5h: 26','b5i: 38')
p.write_text(s)
