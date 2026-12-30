from pathlib import Path
import sys
p=Path(sys.argv[1])/'manet-var53c22-pair.h'
s=p.read_text()
a=s.index('    uint64_t posted=')
b=s.index('    uint64_t check=',a)
s=s[:a]+'''    uint64_t posted=c22_now(),retired=0;
#ifndef B53_HOST
    for(unsigned n=0;n<2000;n++){
        b53_fence(NULL);
        if(c53_result[1]==5 && gx[0x806]==382){retired=c22_now();break;}
        if(!c53_ready(a))return false;
        if(n>=32)f5_wait();
    }
#else
    retired=c22_now();
#endif
    bool done=c13_wait(a,pos,5,NULL);
    b53_fence(NULL);
    unsigned marker=c53_result[193];
    hakios_say("manet-gpu: c22c done=%u first=%#x last=%u timed=%u\\\\n",
        (unsigned)done,marker,c53_result[1],(unsigned)!!retired);
    if(!done || marker!=0x2201)return false;
    c53_result[193]=0;
    b53_fence(NULL);
    if(c53_result[193])return false;
'''+s[b:]
s=s.replace('first=%llu both=%llu','retired=%llu').replace('(unsigned long long)(one-kick),(unsigned long long)((two>one?two:one)-kick)','(unsigned long long)(retired?retired-kick:0)')
assert 'one-kick' not in s and 'two-kick' not in s
p.write_text(s)
