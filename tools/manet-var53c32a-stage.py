"""Pick the most detailed 400-row window. Release each completed tile independently."""
from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53c24-inbox.h'
s=p.read_text().replace('static unsigned adaptive29;',"""static unsigned adaptive29;
#ifndef B53_HOST
static uint64_t c32_window;
unsigned manet_window32(unsigned);
unsigned manet_window32(unsigned frame)
{
    uint64_t w=__atomic_load_n(&c32_window,__ATOMIC_ACQUIRE);
    return (w>>8)==frame?(unsigned)(w&255):32;
}
#endif""")
a=s.index('        /* Late rows')
b=s.index('    }else',a)
s=s[:a]+"""        unsigned score[32]={0},best=0,group=26;
        for(unsigned j=0;j<32;j++)for(unsigned k=6;k<56;k+=14){
            const uint32_t *r=(const uint32_t *)(p+(uint64_t)(56*j+k)*stride);
            for(unsigned x=16;x<828;x+=32)score[j]+=r[x]!=r[x-16];
        }
        for(unsigned j=0;j<=28;j++){
            unsigned sum=score[j]+score[j+1]+score[j+2]+score[j+3];
            if(sum && sum>=best){best=sum;group=j;}
        }
        q->band=group+1;
        __atomic_store_n(&c32_window,((uint64_t)frame<<8)|group,__ATOMIC_RELEASE);
        for(unsigned y=0;y<224;y++)
            memcpy(q->ref[y],p+(uint64_t)(group*56+y)*stride,3312);
"""+s[b:]
p.write_text(s)
p=d/'manet-var53c23-batches.h'
s=p.read_text()
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub('unsigned lock,frame','unsigned ready32,lock,frame')
sub('bool match=v->usable','bool match=__atomic_load_n(&v->ready32,__ATOMIC_ACQUIRE)==31 && v->usable')
sub('bool use=v->frame==frame','bool use=(__atomic_load_n(&v->ready32,__ATOMIC_ACQUIRE)&(1u<<tile)) && v->frame==frame')
sub('        unsigned total=0;',"""        bool cached32=b && view->original && view->group==group;
        __atomic_store_n(&view->ready32,0,__ATOMIC_RELEASE);
        view->sid=sid;view->group=group;view->frame=frame;
        view->usable=0;view->original=0;view->reuses=0;
        __atomic_store_n(&view->hint,((uint64_t)frame<<8)|group,__ATOMIC_RELEASE);
        __atomic_store_n(&view->lock,0,__ATOMIC_RELEASE);
        unsigned total=0;""")
sub('        for(unsigned y=1;y<=98;y++){',"""        unsigned saved=0;
        bool identical=cached32 && !memcmp(&view->input[56*tile],&c24.ref[56*tile],56*3312);
        for(unsigned y=1;y<=98;y++){""")
sub('            for(unsigned x=0;x<828;x++)\n                mix[x]=',"""            /* An exact match to the previous CPU-corrected row is sufficient
             * only if every source byte in this tile is unchanged. */
            if(identical && !memcmp(view->data[98*tile+row],(const void *)(output+1440*y),5760)){
                view->mask[4*tile+row/32]|=1u<<(row%32);
                valid++;saved++;continue;
            }
            for(unsigned x=0;x<828;x++)
                mix[x]=""")
sub('        total+=valid;',"""        total+=valid;
        __atomic_store_n(&view->ready32,(2u<<tile)-1,__ATOMIC_RELEASE);""")
sub('gpu=%llu check=%llu\\n",\n            index','gpu=%llu check=%llu saved=%u at=%llu\\n",\n            index')
sub('(unsigned long long)(checked-retired));\n        }','(unsigned long long)(checked-retired),saved,(unsigned long long)checked);\n        }')
a=s.index('        if(b)memcpy(view->input')
b=s.index('        if(b && b<C29_N)',a)
s=s[:a]+"""        if(b)memcpy(view->input,c24.ref,sizeof(view->input));
        view->usable=total;
        view->original=frame;
        __atomic_store_n(&view->ready32,31,__ATOMIC_RELEASE);
"""+s[b:]
sub('fail32:\n        __atomic_store_n(&view->hint,0,__ATOMIC_RELEASE);\n        __atomic_store_n(&view->lock,0,__ATOMIC_RELEASE);','fail32:\n        __atomic_store_n(&view->hint,0,__ATOMIC_RELEASE);')
p.write_text(s)
