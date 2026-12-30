from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53b5f-test.h'
s=p.read_text().replace('        sleep_calls++;','''        sleep_calls++;
        if(sleep_calls==4){
            j5_r[4]=0x1000006;
            g[0x26c30/4]=stop_fault==10?0x71000001:0x71000000;
            g[0x26c34/4]=0x112;
        }''')
p.write_text(s)
p=d/'manet-var53b5f-cases.h'
s=p.read_text().replace('run<=88;', 'run<=89;').replace('if(stop_fault==9){','''if(stop_fault==10){
            assert(!a.removed && !a.drained && !c17_cleared && !f_bus[0]);
            goto restore_case;
        }
        if(stop_fault==9){''')
p.write_text(s.replace('c17a: 89','c17b: 90'))
