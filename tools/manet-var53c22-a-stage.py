from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53c22-pair.h'
s=p.read_text().replace('c53_result[194]','c53_result[193]').replace('0x61048308','0x61048304')
a=s.index('    for(unsigned n=0;n<100000;n++)')
b=s.index('#else',a)
s=s[:a]+'''    for(unsigned n=0;n<2000;n++){
        b53_fence(NULL);
        if(!one && c53_result[193]==0x2201)one=c22_now();
        if(c53_result[1]==5){two=c22_now();break;}
        if(!c53_ready(a))return false;
        if(n>=32)f5_wait();
    }
'''+s[b:]
k='    if(!c13_wait(a,pos,5,NULL) || c53_result[193]!=0x2201 || !one || !two)return false;'
assert s.count(k)==1
s=s.replace(k,'''    bool done=c13_wait(a,pos,5,NULL);
    b53_fence(NULL);
    unsigned marker=c53_result[193];
    hakios_say("manet-gpu: c22a done=%u first=%#x last=%u sampled=%u/%u\\n",
        (unsigned)done,marker,c53_result[1],(unsigned)!!one,(unsigned)!!two);
    if(!done || marker!=0x2201 || !one || !two)return false;
    /* The ring is retired. Return the draw marker to its initial state. */
    c53_result[193]=0;
    b53_fence(NULL);
    if(c53_result[193])return false;''')
p.write_text(s)
