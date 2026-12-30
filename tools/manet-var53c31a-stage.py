"""Skip unrelated rows before taking a shared reference. Revalidate under lock."""
from pathlib import Path
import sys
d=Path(sys.argv[1])
def edit(name, changes):
    p=d/('manet-var53c'+name+'.h')
    s=p.read_text()
    for k,v in changes:
        assert s.count(k)==1,k
        s=s.replace(k,v)
    p.write_text(s)
edit('23-batches',[
('unsigned lock,frame','uint64_t hint;\n    unsigned lock,frame'),
('v->reuses++;',"""v->reuses++;
        __atomic_store_n(&v->hint,((uint64_t)v->frame<<8)|v->group,__ATOMIC_RELEASE);"""),
('unsigned n=__atomic_load_n(&v->lock',"""if(__atomic_load_n(&v->hint,__ATOMIC_ACQUIRE)!=(((uint64_t)frame<<8)|(y/100)))continue;
        unsigned n=__atomic_load_n(&v->lock"""),
('view->frame=frame;',"""view->frame=frame;
        __atomic_store_n(&view->hint,((uint64_t)frame<<8)|group,__ATOMIC_RELEASE);"""),
('unsigned empty=0;\n        if(!__atomic_compare_exchange_n(&view->lock,&empty,C30_BUSY,false,\n            __ATOMIC_ACQUIRE,__ATOMIC_RELAXED)){if(b)c24_release(9);break;}',r"""unsigned empty=0,tries=0;
        uint64_t limit=c22_now()+100000;
        while(!__atomic_compare_exchange_n(&view->lock,&empty,C30_BUSY,false,
                __ATOMIC_ACQUIRE,__ATOMIC_RELAXED)){
            if(++tries>=1024 || c22_now()>=limit)break;
            empty=0;
        }
        if(empty){
            hakios_say("manet-gpu: c31a busy=%u readers=%u tries=%u\n",b,empty,tries);
            if(b)c24_release(9);
            break;
        }""")])
edit('24-inbox',[
('if(!c53_ready(a) || n>=(b==1?550u:b==9?300u:120u))return false;',r"""bool ok31=c53_ready(a);
        if(!ok31 || n>=(b==1?550u:b==9?300u:120u)){
            if(b==9)hakios_say("manet-gpu: c31a wait=%u ready=%u last=%u\n",n,(unsigned)ok31,last27);
            return false;
        }""")])
