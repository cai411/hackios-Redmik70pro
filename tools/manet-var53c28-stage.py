from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53c1-ring.h'
s=p.read_text()
k='static bool c11_run('
assert s.count(k)==1
s=s.replace(k,(Path(__file__).parent/'manet-var53c28-scale.h').read_text()+k)
k='        pos=377;\n    }else{'
assert s.count(k)==1
p.write_text(s.replace(k,"""        pos=377;
    }else if(!c16_warm){
        if(!c28_scale(a,ring,src,dst))return false;
        pos=377;
    }else{"""))
