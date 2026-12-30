from pathlib import Path
import sys,subprocess
base=Path(sys.argv[1])
subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('manet-var53c14a-test.py')),str(base)],check=True)
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('static unsigned v_requested,v_release;', 'static unsigned v_requested,v_release,sl_case,sleep_calls;')
s=s.replace('if(r==g+0x26c1c/4)assert(v!=1);','''if(r==g+0x26c1c/4 && v==1){
        assert(v_release && f_bells==7 && !direct_case && (!sl_case || sl_case==8));
        sleep_calls++;
    }''')
s=s.replace('if(v==1 && f_inj==56)','if(v==1 && (f_inj==56 || sl_case==8))')
s=s.replace('v_release=1;cc[0x905c/4]=1;g[0x16340/4]=1;', '''v_release=1;g[0x16648/4]=0;
            if(direct_case){cc[0x905c/4]=1;g[0x16340/4]=1;}
            if(sl_case==1)g[0x163b0/4]=2;
            if(sl_case==2)h[29]=28;''')
s=s.replace('        if(f_bells>=3){','''        if(f_bells==6){
            assert(!direct_case && v_release && v==1 && h[16]==228 && h[17]==232 && h[28]==24 && h[29]==24);
            assert(h[440]==0x700321 && h[441]==1 && h[442]==1 && !g[0x16100/4]);
            f_bells++;
            if(sl_case==3)return;
            h[16]=232;h[1260]=0x610321;h[1261]=sl_case==4?0:0x700321;h[1262]=sl_case==5;
            h[29]=28;
            if(sl_case!=6){cc[0x905c/4]=1;g[0x16340/4]=3;}
            if(sl_case==7)g[0x26c30/4]=1u<<30;
            return;
        }
        if(f_bells>=3){''')
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('for(direct_case=0;direct_case<=64;direct_case++){','''for(unsigned run=0;run<=72;run++){
        direct_case=run<=64?run:0;sl_case=run<=64?0:run-64;sleep_calls=0;cc[0x905c/4]=1;''')
s=s.replace('assert(a.reset && !a.removed && !a.drained);','''assert(!a.removed && !a.drained);
        assert(a.reset==(!sl_case || sl_case==8));
        if(c15_retired!=(!direct_case))fprintf(stderr,"run=%u submits=%u commands=%u bells=%u\\n",run,submits,commands,f_bells);
        assert(c15_retired==(!direct_case));
        assert(c15_prepared==(!direct_case && (!sl_case || sl_case==8)));
        assert(sleep_calls==(unsigned)c15_prepared);
        if(!direct_case)assert(f_bells==(sl_case==1 || sl_case==2?6u:7u));''')
p.write_text(s.replace('c14a: 65','c15: 73'))
