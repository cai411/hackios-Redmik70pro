"""Track completed copies, in-place and separate-output Sover on bound panels."""
from pathlib import Path
import runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z87-routing.py'))['attach'](parts)
    def edit(k,a,b,count=1):
        k='manet-z'+k+'.inc'
        if parts[k].count(a.encode())!=count:raise ValueError((k,a))
        parts[k]=parts[k].replace(a.encode(),b.encode())
    parts['manet-z88-spans.inc']=(t/'manet-z88-spans.inc').read_bytes()
    k='manet-z87-panel.inc'
    src=parts[k].decode()
    a=src.index('static void c87_replay(')
    b=src.index('static void c87_finish(',a)
    src=src[:a]+src[b:]
    parts[k]=src.encode()
    edit('87-panel','static int c87_bounds(', '#include "manet-z88-spans.inc"\nstatic int c87_bounds(')
    edit('87-panel','    c87_attempts[p]++;','''    if(!c88_old)c88_old=calloc(C23_CAP,sizeof(*c88_old));
    c88_stat[p].armed++;
    c87_attempts[p]++;''')
    edit('87-panel','    int valid=0;', '    int valid=0;\n    unsigned copies=0;')
    edit('87-panel','    ZB_SET(c87_owner,t->polygon);','    c88_probe((const uint32_t *)t->base,0);\n    ZB_SET(c87_owner,t->polygon);')
    edit('87-panel','if(!covered){c87_incomplete++;goto done;}','if(!covered){if(c41_check(t.base,1))c88_probe(base,1);c87_incomplete++;goto done;}')
    edit('87-panel','count+=row->run[j].n;mixed+=row->run[j].mixed;runs++;','''count+=row->run[j].n;mixed+=row->run[j].mixed&C88_COUNT;runs++;
            if(row->run[j].mixed&C88_COPY)copies+=row->run[j].n;''')
    edit('87-panel','    if(rows!=1792 || !mixed', '''    if(copies==828*1792){
        c88_stat[c87_phase].copy_full++;
        c87_incomplete++;goto done;
    }
    if(rows!=1792 || !mixed''')
    edit('87-panel','if(memcmp(base+i,c23_base+i,3312))','if(!c88_same(base,y))')
    edit('87-panel','        memset(c23_src+i+828', '''        /* Preserve copy semantics with transparent black under those
         * spans only. Never synthesize an uncovered row or missing texel. */
        if(copies)for(unsigned j=0;j<c75_rows[y].count;j++){
            struct c75_run r=c75_rows[y].run[j];
            if(r.mixed&C88_COPY)memset(c23_base+i+r.x,0,r.n*4);
        }
        memset(c23_src+i+828''')
    edit('87-panel','if(memcmp(base+y*832,c23_base+y*832,3312))','if(!c88_same(base,y))')
    edit('87-panel','    c87_whole++;','''    c88_stat[c87_phase].committed+=covered-copies;
    c88_stat[c87_phase].forwarded+=copies;
    c87_whole++;''')
    edit('87-panel','c72_used+=covered;c73_over+=covered;', 'c72_used+=covered;c73_over+=covered-copies;c73_copy+=copies;')
    edit('87-panel','static void c87_dump(void){','static void c87_dump(void){\n    c88_dump();')
    edit('41-plane','#include "manet-z46-nearest.inc"', 'static void c88_copy(uint32_t *,unsigned,unsigned);\n#include "manet-z46-nearest.inc"')
    edit('46-nearest','        if(!c47_copy(info,sd,k,n,d))draw->original[k](sd,n,d,flags);',
         '''        int fast=c47_copy(info,sd,k,n,d);
        if(!fast)draw->original[k](sd,n,d,flags);
        c88_copy(d,n,fast?1:2);''')
    edit('16e-render','        c36_note(N,sd,d,n,NULL);','        c88_copy(d,n,2);c36_note(N,sd,d,n,NULL);')
    edit('16f-render','    if(c50_current.desktop && ZB_GET(c87_owner) &&','    if(c50_current.desktop &&')
    return parts
