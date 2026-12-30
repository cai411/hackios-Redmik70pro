from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53c1-ring.h'
s=p.read_text().replace('manet-var53c21-layer.h','manet-var53c22-pair.h').replace('c21_copy(','c22_copy(')
p.write_text(s)
p=d/'manet-var53c20-worker.h'
s=p.read_text()
a=s.index('    if(!__atomic_load_n(&c20_first')
b=s.index('    unsigned zero=0;',a)
s=s[:a]+'''    if(__atomic_load_n(&c20_first,__ATOMIC_ACQUIRE)){
        __atomic_store_n(&c20_latest,shown,__ATOMIC_RELEASE);
        return;
    }
    if(!c22_present(shown,base))return;
    __atomic_store_n(&c20_latest,shown,__ATOMIC_RELEASE);
    shown=c22[0].frame;
'''+s[b:]
s=s.replace('__atomic_load_n(&c21_state,__ATOMIC_ACQUIRE)==3','c22_state(0)==4 && c22_state(1)==4')
assert 'c21_' not in s
p.write_text(s)
