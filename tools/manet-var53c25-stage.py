from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53c20-worker.h'
s=p.read_text().replace('i<340','i<800').replace(' && !__atomic_load_n(&c24a_signal,__ATOMIC_ACQUIRE)',' && c22_state(0)!=3')
s=s.replace('    if(!c22_present(shown,base))return;',"""    if(!c22_present(shown,base)){
#ifndef B53_HOST
        if(c22_state(0)==3)thread_wakeup(&c24a_signal);
#endif
        return;
    }""")
p.write_text(s)
p=d/'manet-var53c24-inbox.h'
p.write_text(p.read_text().replace('b==2?5:0','b==8?5:0'))
p=d/'manet-var53c23-batches.h'
s=p.read_text()
s="""/* Nine pairs in the original ring footprint. 19 NOP words, 20 copies
 * (eight rows per packet) and eighteen independent events. */
"""+s[s.index('static unsigned c23_mask'):]
for old,new in [
('return b==1?', 'return (b&1)?'),('pos=160','pos=172'),('b<3;b++','b<9;b++'),
('3*rows','6*(rows/8)'),('b==2','b==8'),('b<2','b<8'),
('bool live=b &&','unsigned slot=taken&1;\n        bool live=b &&'),
('b-1','slot'),('c53_pkt(0x10,6)','c53_pkt(0x10,18)'),('ring+154,0,6*4','ring+154,0,18*4'),
('rows/2','rows/8'),('6656*k','26624*k'),('=1664;','=6656;'),
('c24 pairs=3 jobs=6','c25 pairs=9 jobs=18'),('26496-6624','105984-6624')]:
    assert old in s,old
    s=s.replace(old,new)
p.write_text(s)
