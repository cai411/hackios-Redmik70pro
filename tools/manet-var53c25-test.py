from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53b5f-test.h'
s=p.read_text()
a=s.index('static void c23_emulate(')
b=s.index('static void c1_emulate(',a)
t=s[a:b]
t=t[:t.index('    static const unsigned start')]+"""    unsigned pos=b?206+22*(b-1):172,chunks=b?1:2;
    unsigned end=206+22*b;
    assert(b<=8);
"""+t[t.index('    assert(gx'):]
for old,new in [('end[b]','end'),('b<2','b<8'),('b?266:40','b?pos:40'),('b?0x2302:4','b?0x2300+2*b:4'),('==6 &&','==18 &&'),('1664','6656'),('6656*(8*j+k)','26624*(2*j+k)'),('6656*k);','26624*k);'),('b==2','b==8')]:
    assert old in t,old
    t=t.replace(old,new)
p.write_text(s[:a]+t+s[b:].replace('c23_emulate(gx,ptr,ring,2)','c23_emulate(gx,ptr,ring,8)'))
p=d/'manet-var53b5f-cases.h'
p.write_text(p.read_text().replace('c24a: 95','c25: 95'))
