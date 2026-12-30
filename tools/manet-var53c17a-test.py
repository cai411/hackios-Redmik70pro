from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53b5f-test.h'
s=p.read_text().replace('stop_fault==1','(stop_fault==1 || stop_fault==9)')
p.write_text(s)
p=d/'manet-var53b5f-cases.h'
s=p.read_text().replace('run<=87;', 'run<=88;').replace('if(stop_fault){','''if(stop_fault==9){
            assert(a.removed && a.drained && c17_cleared==3 && f_sync==2);
            goto restore_case;
        }
        if(stop_fault){''')
p.write_text(s.replace('c17: 88','c17a: 89'))
p=d/'manet-var53c1-ring.h'
s=p.read_text().replace('unsigned v=a->bus[1];','unsigned v=stop_fault==9 && (k&1)?1:a->bus[1];')
p.write_text(s)
