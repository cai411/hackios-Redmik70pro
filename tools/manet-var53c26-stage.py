from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53c24-inbox.h'
s=p.read_text()
a=s.index('static struct c24_inbox c24;')
b=s.index('static void c24_capture')
s=s[:a]+"""/* Producer owns wr, consumer owns rd. A slot cannot be reused until
 * both GPU events and the comparison have retired. */
static struct c24_inbox fifo[4];
static unsigned wr,rd,phase26,drop26;
#define c24 (fifo[rd&3u])
static unsigned row26(unsigned y)
{
#ifdef B53_HOST
    return y;
#else
    /* Interleave two grids. The first eight are compared every batch. */
    return 56u+224u*(y&7u)+112u*(y>>3);
#endif
}
"""+s[b:]
a=s.index('    unsigned expected=0;')
b=s.index('static void c24_close')
t=s[a:b].replace('c24.phase','phase26').replace('c24.drops','drop26').replace('c24.','q->').replace('(uint64_t)y*stride','(uint64_t)row26(y)*stride')
t=t.replace('    unsigned expected=0;', '    struct c24_inbox *q=&fifo[wr&3u];\n    unsigned expected=0;').replace('    unsigned captured=2;', '    struct c24_inbox *q=&fifo[wr&3u];\n    unsigned captured=2;').replace('#ifndef B53_HOST','        wr++;\n#ifndef B53_HOST')
s=s[:a]+t+s[b:]
a=s.index('    unsigned old=')
b=s.index('static bool c24_take')
s=s[:a]+"""    for(unsigned i=0;i<4;i++){
        unsigned old=__atomic_exchange_n(&fifo[i].state,5,__ATOMIC_ACQ_REL);
        if(old!=1 && old!=5)memset(fifo[i].ref,0,sizeof(fifo[i].ref));
    }
    __atomic_store_n(&phase26,0,__ATOMIC_RELEASE);
}
"""+s[b:]
s=s.replace('c24.phase','phase26').replace('b==8?5:0,__ATOMIC_RELEASE);','5,__ATOMIC_RELEASE);\n    else __atomic_store_n(&c24.state,0,__ATOMIC_RELEASE);\n    rd++;').replace('    __atomic_store_n(&c24.state,5','    if(b==8)__atomic_store_n(&c24.state,5')
p.write_text(s)
for name in ('c1-ring','c23-batches','c22-pair','c20-worker'):
    p=d/('manet-var53'+name+'.h')
    s=p.read_text().replace('c24.phase','phase26').replace('c24.drops','drop26')
    if name=='c22-pair':
        s=s.replace('(uint64_t)y*stride','(uint64_t)row26(y)*stride')
    if name=='c20-worker':
        s=s.replace('!__atomic_load_n(&c20_first,__ATOMIC_ACQUIRE)','c22_state(0)!=3').replace('i<2450','i<2350').replace('c25b window=1 wait_pair=1','c26 window=1 slots=4')
    if name=='c1-ring':
        s=s.replace('1200000000ULL','9000000000ULL').replace('n<120 && !__atomic_load_n(&c20_first','n<900 && !__atomic_load_n(&c20_first')
    if name=='c23-batches':
        s=s.replace('            c24_release(b);',r"""            hakios_say("manet-gpu: c26 batch=%u fifo=%u retired=%u\n",b,rd&3u,rd+1);
            c24_release(b);""")
    p.write_text(s)
