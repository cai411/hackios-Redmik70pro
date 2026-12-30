"""Instrument synchronous worker spans. Extend nonprojected rows with
the same fixed-point kernel and keep runtime validation per width bin."""
from pathlib import Path
import hashlib,runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z92-routing.py'))['attach'](parts)
    def edit(key,a,b,count=1):
        k='manet-z'+key+'.inc'
        if parts[k].count(a.encode())!=count:raise ValueError((k,a))
        parts[k]=parts[k].replace(a.encode(),b.encode())
    src=(t/'manet-z16e-pixels.c').read_bytes()
    if hashlib.sha256(src).hexdigest()!='514e120126d3484b7b165051c13fc6feeb07d3c46f3271fb688437e1c078a49b':
        raise ValueError('pixel source')
    wide=src.decode().split('int zc_pixels(')[0].replace('int zd_pixels(','int c93_wide(')
    i=wide.index('    /* Mode 5 can emit')
    j=wide.index('    const uint8_t *info=plane(sd);',i)
    wide=wide[:i]+'''    if(!sd || !dst || !variant || variant>4 || n<=256 || n>828)return -1;
'''+wide[j:]
    parts['manet-z93-wide.c']=wide.encode()
    edit('16e-render','static void zc_touch(','''extern int c93_wide(const uint8_t *,unsigned,uint32_t *,unsigned);
static int c93_pixels(const uint8_t *sd,unsigned n,uint32_t *d,unsigned k){
    return k && n>256 ? c93_wide(sd,n,d,k) : zd_pixels(sd,n,d,k);
}
static void zc_touch(''')
    for name in ('trial','dst'):
        edit('16e-render',f'zd_pixels(sd,n,{name},k)',f'c93_pixels(sd,n,{name},k)')
    edit('16e-render','    if(!k && mode==5 && n>256 && n<=2048)',
         '    if(k && k<=4 && n>256 && n<=828)len=n<=512?5:6;\n    if(!k && mode==5 && n>256 && n<=2048)')
    # With the first worker recording, suppress old chain capture and its
    # copies. c58_begin is still the original no-op used by older fixtures.
    parts['manet-z93-cost.inc']=(t/'manet-z93-cost.inc').read_bytes()
    edit('58-cost','static void c58_dump(void){','#include "manet-z93-cost.inc"\nstatic void c58_dump(void){\n    c93_dump();')
    for key,num in [('16e-render',2),('16f-render',4)]:
        edit(key,'uint64_t tick58=c58_begin();','uint64_t tick58=c58_begin(),tick93=c93_begin();',num)
        for op in (['N',5] if key=='16e-render' else [6,7,8,9]):
            edit(key,f'c58_end(tick58,{op},n);',f'c93_end(tick93,{op});c58_end(tick58,{op},n);')
    edit('50-dispatch','    zc_ref15(block,index);','''    struct c93_probe *saved93=c93_active;
    struct c93_probe *q93=c93_selected(t)?c93_probe+(c50_slot_for(state)-c50_slots):NULL;
    c93_active=index?NULL:q93;
    if(q93)c93_enter(q93,mach_absolute_time());
    zc_ref15(block,index);
    if(q93)c93_leave(q93,mach_absolute_time());
    c93_active=saved93;''')
    edit('50-dispatch','    zc_ref10(v,n,state);','''    struct c93_probe *q93=slot && c93_selected(slot->tag)?c93_probe+(slot-c50_slots):NULL;
    uint64_t a93=0;
    if(q93){*q93=(struct c93_probe){.first=~(uint64_t)0};a93=mach_absolute_time();}
    zc_ref10(v,n,state);
    if(q93)c93_join(q93,slot->tag.phase76,a93,mach_absolute_time());''')
    # One relaxed update for a run of repeated fast sampler bins. Calls,
    # wins and audit cadence are untouched. Flush before the worker exits.
    edit('76-live','static _Thread_local struct c92_local *c92_worker;', '''static _Thread_local struct c92_local *c92_worker;
struct c93_bin {uint64_t *key,sum;};
static _Thread_local struct c93_bin *c93_bin;
static inline void c93_flush(struct c93_bin *b){
    if(b->key)__atomic_fetch_add(b->key,b->sum,__ATOMIC_RELAXED);
    b->key=NULL;b->sum=0;
}''')
    edit('16e-render','    ZD_INC(s->fast,(1ULL<<32)+n);','''    struct c93_bin *b=c93_bin;
    if(!b){ZD_INC(s->fast,(1ULL<<32)+n);return;}
    if(b->key!=&s->fast){c93_flush(b);b->key=&s->fast;}
    b->sum+=(1ULL<<32)+n;''')
    edit('50-dispatch','    zc_ref15(block,index);','''    struct c93_bin bin93={0},*prior93=c93_bin;
    c93_bin=t.phase76?&bin93:NULL;
    zc_ref15(block,index);
    c93_bin=prior93;c93_flush(&bin93);''')
    # Vectorize the exact mixed-alpha test; memcpy permits unaligned input.
    edit('23-client','    unsigned count=0;\n    for(unsigned x=0;x<n;x++){\n        uint32_t a=f[x]>>24;', '''    typedef unsigned vec93 __attribute__((vector_size(16)));
    vec93 sum={0},one={1,1,1,1};
    while(n>=4){
        vec93 u,v;memcpy(&u,f,16);memcpy(&v,b,16);
        u>>=24;v>>=24;
        sum+=one & (u>0) & (u<255) & (v>0);
        f+=4;b+=4;n-=4;
    }
    unsigned count=sum[0]+sum[1]+sum[2]+sum[3];
    for(unsigned x=0;x<n;x++){
        uint32_t a=f[x]>>24;''')
    # Short jobs resolved by CPU have not overwritten the prior GPU result.
    # Preserve its immutable history only if no packet was attempted.
    edit('90-upstream','unsigned mixed,unsigned ok){','unsigned mixed,unsigned ok,unsigned issued){')
    edit('90-upstream','if(c76_count)c90_last.phase=0;', 'if(issued)c90_last.phase=0;',2)
    edit('76-live','    unsigned used=s->used,mixed=s->mixed;', '    unsigned used=s->used,mixed=s->mixed,issued93=0;')
    edit('76-live','        c23_issue(NULL);ok=c23_accept();','        issued93=1;c23_issue(NULL);ok=c23_accept();')
    edit('76-live','s->mixed-mixed,ok);','s->mixed-mixed,ok,issued93);')
    return parts
