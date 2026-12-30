"""Use render bounds for matching and batch plain-copy diagnostics per worker."""
from pathlib import Path
import runpy

def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z102-routing.py'))['attach'](parts)
    def edit(key,a,b):
        key='manet-z'+key+'.inc'
        if parts[key].count(a.encode())!=1:raise ValueError((key,a))
        parts[key]=parts[key].replace(a.encode(),b.encode())
    def live(a,b):edit('76-live',a,b)
    anchor='static void c102_row_done('
    live(anchor,(t/'manet-z103-bounds.inc').read_text()+'\n'+anchor)
    anchor='    if(pair){\n        /* A disjoint successor'
    live(anchor,'''    struct c103_rect projected=upstream?c103_project(t,v,n,state):(struct c103_rect){0};
'''+anchor)
    live('if(c91_intersects(v,n))ZB_ADD','if(c103_intersects(projected,v,n))ZB_ADD')
    live('if(c90_phase)c102_open(t,v,n);','if(c90_phase)c103_bounds(t,v,n,projected);')
    live('    unsigned total=0,small=0,rect=', '''    struct c103_stat *a=c103_stats+t.phase76;
    a->joined++;a->shift+=c103_current.shift;a->clip+=c103_current.clip;
    unsigned mx=0,my=0,missing=0;
    unsigned total=0,small=0,rect=''')
    live('    for(unsigned y=0;y<t.height;y++){\n        struct c102_row', '''    if(!rect)a->shape++;
    for(unsigned y=0;y<t.height;y++){
        struct c102_row''')
    live('if(expected)rect=0;continue;', 'if(expected){rect=0;missing=1;}continue;')
    live('        total+=r->n;small+=r->short_px;', '''        if(!expected)my=1;
        if(r->l!=c102_l || r->r!=c102_r || r->n!=r->r-r->l)mx=1;
        total+=r->n;small+=r->short_px;''')
    live('    if(total<used){s->unhandled++;return;}', '''    if(total<used){s->unhandled++;a->joined--;a->shift-=c103_current.shift;a->clip-=c103_current.clip;return;}
    a->x+=mx;a->y+=my;a->missing+=missing;''')
    live('    s->rect++;s->all_gpu+=used==total;', '''    if(c103_current.shift || c103_current.clip)a->translated++;
    s->rect++;s->all_gpu+=used==total;''')
    live('c102_dump();','c102_dump();c103_dump();')
    # c76 already computed this count on the exact inputs. Reuse only for
    # a full matched run; subranges still require their own count.
    live('c90_pack(y,x+l,pos,fg+l,bg+l,h-l);','c90_pack(y,x+l,pos,fg+l,bg+l,h-l,mixed);')
    edit('91-rows','const uint32_t *fg,const uint32_t *bg,unsigned n){',
         'const uint32_t *fg,const uint32_t *bg,unsigned n,unsigned mix_all){')
    edit('91-rows','unsigned mix=c23_overlap(fg+o,input,k);','''unsigned mix;
                if(k==n){mix=mix_all;C76_ADD(c103_reuse,k);}
                else mix=c23_overlap(fg+o,input,k);''')
    live('static unsigned c103_batches,c103_batched,c103_reuse;','static unsigned c103_batches,c103_batched;')
    live('#include "manet-z90-upstream.inc"','static unsigned c103_reuse;\n#include "manet-z90-upstream.inc"')
    edit('47-direct','static unsigned c47_rows,','''struct c103_copy {unsigned rows,pixels,full,phase,nearest;};
static _Thread_local struct c103_copy *c103_local;
static unsigned c47_rows,''')
    edit('47-direct','''    ZB_ADD(c47_rows);__atomic_fetch_add(&c47_pixels,n,__ATOMIC_RELAXED);
    if(n==828 && h==1792)ZB_ADD(c47_full);''','''    if(c103_local){
        c103_local->rows++;c103_local->pixels+=n;
        c103_local->full+=(n==828 && h==1792);
    }else{
        ZB_ADD(c47_rows);__atomic_fetch_add(&c47_pixels,n,__ATOMIC_RELAXED);
        if(n==828 && h==1792)ZB_ADD(c47_full);
    }''')
    edit('88-spans','if(copy==1)C76_ADD(s->nearest,n);','''if(copy==1 && !active && c103_local && c103_local->phase==p)c103_local->nearest+=n;
    else if(copy==1)C76_ADD(s->nearest,n);''')
    edit('50-dispatch','    zc_ref15(block,index);','''    struct c103_copy copy={.phase=ZB_GET(c76_held)},*outer_copy=c103_local;
    c103_local=t.desktop?&copy:NULL;
    zc_ref15(block,index);
    c103_local=outer_copy;
    if(copy.rows){
        C76_ADD(c47_rows,copy.rows);C76_ADD(c47_pixels,copy.pixels);
        if(copy.full)C76_ADD(c47_full,copy.full);
        ZB_ADD(c103_batches);C76_ADD(c103_batched,copy.rows);
    }
    if(copy.nearest)C76_ADD(c88_stat[copy.phase].nearest,copy.nearest);''')
    return parts
