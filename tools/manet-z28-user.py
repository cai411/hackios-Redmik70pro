"""Trace content through CA intermediates, with explicit provenance counts."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z27-user.py'))
base=prior['base']
stage=tools.parent/'out/z28-parts'
library=stage/'libhakios26.dylib'
library_pin='0757ddd224c062577def009784c0a88101ab2ed8e63d7c3c4f7a845778163c2d'
def inputs():
    parts=prior['inputs']()
    def edit(name,key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    c='manet-z24-client.inc'
    e='manet-z16e-render.inc'
    for name in ('manet-z28-track.inc','manet-z28-pair.inc'):
        parts[name]=(tools/name).read_bytes()
    edit(c,'static void c24_init(void){','#include "manet-z28-track.inc"\nstatic void c24_init(void){')
    edit(c,'(k!=1 && k!=2)','(k>2)')
    edit(c,'    if(!info || c24_word(sd+56)!=65536)return;', '''    if(!info || c24_word(sd+56)!=65536)return;
    if(!k){
        const uint8_t *v,*delta;
        memcpy(&v,sd+16,8);memcpy(&delta,sd+24,8);
        if(sd[48]!=5 || !v || !delta || c24_word(sd+64) ||
           c24_word(v+12)!=0x3f800000u || c24_word(delta+12))return;
        ZB_ADD(c28_project);
    }''')
    edit(e,'(N==1 || N==2)?c26_scope()', '(N<=2)?c26_scope()')
    edit(c,'    memcpy(r->data,d,4*n);r->epoch=epoch;', '    r->epoch=epoch;c28_save(r,d,1);')
    edit(c,'r->depth=q->depth;memcpy(r->data,dst,4*n);r->epoch=epoch;',
        'r->depth=q->depth;r->epoch=epoch;c28_save(r,dst,q->depth);ZB_ADD(c28_outputs);')
    edit(c,'    c24.n+=added;', '''    c24.n+=added;
    if(c24.n>ZB_GET(c28_peak)){ZB_SET(c28_peak,c24.n);ZB_SET(c28_peak_area,w*h);}''')
    # In independent windows prefer rectangles with evidence of an origin.
    edit(c,'        c24.epoch=epoch;c24.group=g;', '''        if((epoch&C26_BUCKET) && (f->x || f->y))return;
        c24.epoch=epoch;c24.group=g;''')
    a=parts[c].index(b'static int c24_pair(')
    b=parts[c].index(b'static void c24_dump(',a)
    parts[c]=parts[c][:a]+b'#include "manet-z28-pair.inc"\n'+parts[c][b:]
    edit(c,'    c26_dump();','    c26_dump();c28_log();')
    edit(e,'static void zc_draw5(', 'static void c28_matrix_impl(')
    edit(e,'extern void zc_ref6(','''static void zc_draw5(uint32_t *dst,const uint32_t *src,unsigned long n,const float *m){
    struct c24_row *r=NULL;
    if(c28_pos && n && n<=CA23_WIDTH && src && dst && c23_window())r=c28_find(src,(unsigned)n);
    c28_matrix_impl(dst,src,n,m);
    if(r && r->epoch==c26_scope()){
        c28_save(r,dst,r->depth);
        ZB_ADD(c28_matrix);
    }
}
extern void zc_ref6(''')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')
