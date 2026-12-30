from pathlib import Path
import sys,subprocess
base=Path(sys.argv[1])
subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('manet-var53c15-test.py')),str(base)],check=True)
p=base/'manet-var53b5f-test.h'
s=p.read_text().replace('(!sl_case || sl_case==8)','(!sl_case || sl_case>=8)')
s=s.replace('if(v==2 && f_inj!=40){','''if(v==1){g[0x26c20/4]=1;j5_r[257]=1;}
        if(v==2 && sl_case!=9 && f_inj!=40){
            if(sl_case!=8){j5_r[257]=0;}''')
s=s.replace('if(sl_case!=6){','''g[0x163b0/4]=15;
            if(sl_case==10)j5_r[0x34a]=0;
            if(sl_case!=6){''')
p.write_text(s)
p=base/'manet-var53b5f-cases.h'
s=p.read_text().replace('run<=72','run<=74').replace('sl_case==8','sl_case>=8')
s=s.replace('g[0x16340/4]=1;', '''g[0x16340/4]=1;
        for(unsigned j=0;j<10;j++)j5_r[r5_tcs_index[j]]=1;''')
s=s.replace('assert(sleep_calls==(unsigned)c15_prepared);','''assert(sleep_calls==(!c15_prepared || sl_case==10?0u:sl_case?1u:2u));
        if(!direct_case && !sl_case)assert(j5_r[257]==1 && (j5_r[4]&65536) && !g[0x26c1c/4]);''')
p.write_text(s.replace('c15: 73','c15a: 75'))
