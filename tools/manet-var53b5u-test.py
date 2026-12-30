from pathlib import Path
import sys
base=Path(sys.argv[1])
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
p=base/'manet-var53b5f-test.h'
s=p.read_text()
edit('        if(f_bells>=3){','''        if(f_bells>=6){
            unsigned tx=h[16],rx=h[28];
            uint32_t *cmd=h+212+tx,*msg=h+1236+rx;
            assert(h[29]==rx && f_bells<=8);
            if(f_bells==6){
                assert(tx==228 && rx==24 && h[17]==232 && cmd[0]==0x70010a && cmd[3]==0xfafafafa);
                f_bells++;
                if(f_inj==66)return;
                h[16]=h[17];
                msg[0]=0xb14;msg[1]=1;msg[4]=9;msg[5]=1;msg[7]=55;msg[9]=0x1050;msg[10]=0xc0c;
                if(f_inj==67)msg[4]|=128;
                if(f_inj==68)msg[9]=0x100001;
                if(f_inj==69)msg[10]=21;
                if(f_inj==70)msg[5]=19;
                if(f_inj==71)msg[0]=0xff14;
                h[29]=rx+12;
                return;
            }
            if(f_bells==7){
                assert(tx==232 && rx==36 && h[17]==244 && cmd[0]==0x810b14 && cmd[1]==0xb14);
                assert(cmd[2]==0x60040000 && cmd[8]==cmd[2] && cmd[6]==55 && cmd[9]==8192);
                f_bells++;h[16]=h[17];
                msg[0]=0x36e;msg[1]=11;msg[2]=12;h[29]=rx+4;
                return;
            }
            assert(tx==244 && rx==40 && h[17]==252 && cmd[0]==0x91066e && cmd[1]==0x36e);
            assert(cmd[2]==11 && cmd[3]==12 && !cmd[4] && !cmd[5]);
            f_bells++;h[16]=h[17];
            msg[0]=0x1030a;msg[1]=0x70010a;msg[2]=0;h[29]=rx+4;
            if(f_inj==72)msg[1]^=1;
            if(f_inj==73)msg[2]=1;
            if(f_inj==74)h[29]=1024;
            return;
        }
        if(f_bells>=3){''')
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text()
edit('f_inj<=65;','f_inj<=74;')
edit('                    else assert(f_bells==6 && h[16]==228','''                    else if(f_inj>=66 && f_inj<=71)assert(f_bells==7 && h[28]==24);
                    else if(f_inj>=72)assert(f_bells==9 && h[28]==40);
                    else if(f_inj!=44)assert(f_bells==9 && h[28]==44 && h[29]==44 && u5_count==1);
                    else assert(f_bells==6 && h[16]==228''')
edit('a.ack && f_bells==6','a.ack && f_bells==9')
edit('b5q: 66','b5u: 75')
p.write_text(s)
