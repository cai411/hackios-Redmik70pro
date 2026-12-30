from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53c1-ring.h'
s=p.read_text()
a=s.index('    for(unsigned y=0;y<32;y++){',s.index('unsigned pos=153;'))
b=s.index('    pos+=5;',a)
s=s[:a]+'''    if(c16_warm==3){
        if(!c21_copy(a,ring,src,dst))return false;
        pos=377;
    }else{
'''+''.join('    '+line for line in s[a:b].splitlines(True))+'    }\n'+s[b:]
p.write_text(s.replace('static bool c11_run(', '#include "manet-var53c21-layer.h"\nstatic bool c11_run('))
p=d/'manet-var53c20-worker.h'
s=p.read_text()
k='    __atomic_store_n(&c20_latest'
assert s.count(k)==1
p.write_text(s.replace(k,'''    if(!__atomic_load_n(&c20_first,__ATOMIC_ACQUIRE) &&
       (__atomic_load_n(&c21_state,__ATOMIC_ACQUIRE)!=2 || shown!=c21_frame || base!=c21_sid))return;
'''+k).replace('return ok && c19.done==4','return ok && __atomic_load_n(&c21_state,__ATOMIC_ACQUIRE)==3 && c19.done==4'))
