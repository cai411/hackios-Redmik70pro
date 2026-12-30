from pathlib import Path
import sys
base=Path(sys.argv[1])
p=base/'manet-var53b5f-test.h'
s=p.read_text()
a=s.index('        if(f_bells>=6){')
b=s.index('        if(f_bells>=3){',a)
s=s[:a]+'''        if(v==(1u<<30)){
            assert(f_bells==12 && !v_requested && h[28]==80 && g[0x16340/4]==1);
            v_requested=1;
            if(f_inj!=77)g[0x16648/4]=1u<<31;
            if(f_inj!=78)g[0x16340/4]=0;
            return;
        }
        if(v==(1u<<31)){
            assert(v_requested && !v_release && g[0x16644/4]==v);
            v_release=1;g[0x16340/4]=1;
            return;
        }
        if(f_bells>=6){
            unsigned tx=h[16],rx=h[28],i=f_bells-6;
            uint32_t *cmd=h+212+tx,*msg=h+1236+rx;
            assert(v==1 && i<=5 && h[29]==rx);
            if(i==0)assert(tx==228 && rx==24 && h[17]==232 && cmd[0]==0x70010a);
            else if(i<5)assert(h[17]==tx+12 && cmd[0]==(((7+i)<<20)|0x10b14) && cmd[1]==(((5+i)<<20)|0xb14));
            else assert(tx==280 && rx==76 && h[17]==284 && cmd[0]==0xc0041e && cmd[1]==1 && cmd[2]==1 && cmd[3]==1);
            f_bells++;
            if(!i && f_inj==66)return;
            h[16]=h[17];
            if(i<4){
                static unsigned kinds[]={2,15,16,1},flags[]={0x33f,0x339,0x178,0x37b};
                msg[0]=((6+i)<<20)|0xb14;msg[1]=1;msg[4]=flags[i];msg[5]=kinds[i];
                msg[7]=i==3?26:kinds[i];msg[9]=i<2?4096:32768;
                if(f_inj==67)msg[4]|=128;
                if(f_inj==68)msg[9]=0x100001;
                if(f_inj==69)msg[10]=21;
                if(f_inj==70)msg[5]=19;
                if(f_inj==71)msg[0]=0xff14;
                h[29]=rx+12;
                return;
            }
            msg[0]=i==4?0xa1030a:0xb1031e;msg[1]=i==4?0x70010a:0xc0041e;
            msg[2]=0;h[29]=rx+4;
            if(f_inj==72 || (i==5 && f_inj==75))msg[1]^=1;
            if(f_inj==73 || (i==5 && f_inj==76))msg[2]=1;
            if(f_inj==74)h[29]=1024;
            if(f_inj==79)g[0x16648/4]=1u<<31;
            return;
        }
'''+s[b:]
p.write_text('static unsigned v_requested,v_release;\n'+s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('f_inj<=74','f_inj<=79').replace('f_released=f_bells=', 'v_requested=v_release=f_released=f_bells=')
s=s.replace('else if(f_inj>=72)assert(f_bells==9 && h[28]==40);','''else if(f_inj>=72 && f_inj<=74)assert(f_bells==11 && h[28]==72);
                    else if(f_inj==75 || f_inj==76)assert(f_bells==12 && h[28]==76 && !v_requested);
                    else if(f_inj==79)assert(f_bells==11 && h[28]==76 && !v_requested);''')
s=s.replace('f_bells==9 && h[28]==44 && h[29]==44 && u5_count==1','f_bells==12 && h[28]==80 && h[29]==80 && u5_count==4 && v_requested && v_release')
s=s.replace('a.ack && f_bells==9','a.ack && f_bells==12').replace('b5u: 75','b5v: 80')
p.write_text(s)
