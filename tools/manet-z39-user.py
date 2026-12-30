"""Query the producing plane separately from the BGRA target."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z38-user.py'))
base=prior['base']
stage=tools.parent/'out/z39-parts'
library=stage/'libhakios26.dylib'
library_pin='95cf357ba2b71a3c13f248048af5de7edf93a3dbf38a1bc091867b33537dcda2'
def inputs():
    parts=prior['inputs']()
    def edit(name,key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    c='manet-z37-client.inc'
    d='manet-z36-client.inc'
    edit(d,'unsigned n,kind,w,h,matrix;', 'unsigned n,kind,w,h,matrix;uint64_t stride;')
    edit(d,'    uintptr_t base=0;', '    uintptr_t base=0;uint64_t stride=prior?prior->stride:0;')
    edit(d,'else if(sd && (k<=2 || k==7))','else if(sd && (k<=4 || k==7))')
    edit(d,'            memcpy(&base,info,8);','            memcpy(&base,info,8);memcpy(&stride,info+16,8);')
    edit(d,'    r->base=base;', '    r->stride=stride;r->base=base;')
    edit(c,'static void c37_before(','''static unsigned c39_n,c39_fail,c39_half,c39_alpha,c39_color,c39_mapped,c39_exact;
static unsigned c39_locked,c39_sid,c39_w,c39_h,c39_pitch,c39_dest,c39_pairs,c39_kind;
static _Thread_local unsigned c39_focus;
static void c39_query(const struct c36_record *p,const uint32_t *bg,unsigned n){
    if(!p->base || !p->stride || !n || n>828 || ZB_GET(c39_n)>=2048)return;
    unsigned bytes=p->kind==7?8:p->kind==3 || p->kind==4?1:4;
    if(ZB_ADD(c39_n)>=2048)return;
    if(bytes==8)ZB_ADD(c39_half);else if(bytes==1)ZB_ADD(c39_alpha);else ZB_ADD(c39_color);
    struct ca31_req q={.ptr={p->base,0,0},.n=1,.pad=bytes==4?0:bytes};
    if(ioctl(zd_fd,_IOWR('H',52,struct ca31_req),&q)){ZB_ADD(c39_fail);return;}
    struct ca31_view *s=q.view;
    int exact=0;
    if(c31_valid(s)){
        ZB_ADD(c39_mapped);
        if(s->writers)ZB_ADD(c39_locked);
        exact=s->pitch==p->stride && s->x<=s->w && s->y<=s->h &&
              p->w<=s->w-s->x && p->h<=s->h-s->y;
        if(exact){
            ZB_ADD(c39_exact);ZB_SET(c39_sid,s->sid);ZB_SET(c39_kind,p->kind);
            ZB_SET(c39_w,s->w);ZB_SET(c39_h,s->h);ZB_SET(c39_pitch,s->pitch);
        }
    }
    struct ca31_req dest={.ptr={0,(uintptr_t)bg,0},.n=n};
    if(ioctl(zd_fd,_IOWR('H',52,struct ca31_req),&dest)){ZB_ADD(c39_fail);return;}
    struct ca31_view *b=dest.view+1;
    if(c31_valid(b) && b->writers==1 && b->w==828 && b->h==1792 && b->pitch==3328){
        ZB_ADD(c39_dest);c39_focus=1;
        if(exact && !s->writers && s->sid!=b->sid)ZB_ADD(c39_pairs);
    }
}
static void c37_before(''')
    edit(c,'if(f->kind<10 && c23_overlap(fg,bg,n))ZB_ADD(c38_mixed[f->kind]);',
         'if(f->kind<10 && c23_overlap(fg,bg,n)){ZB_ADD(c38_mixed[f->kind]);c39_query(f,bg,n);}')
    edit('manet-z16f-render.inc','    if(track)c37_before','    c39_focus=0;\n    if(track)c37_before')
    edit('manet-z32-client.inc','    if(c32_hint && addr-', '    if(!c39_focus && c32_hint && addr-')
    edit('manet-z32-client.inc','    if((!c32_hint || addr-', '    if(!c39_focus && (!c32_hint || addr-')
    edit(c,'static void c37_dump(void){',r'''static void c37_dump(void){
    say("manet-z39: sources=%u failed=%u half=%u alpha=%u color=%u mapped=%u exact=%u locked=%u dest=%u pairs=%u sid=%u kind=%u w=%u h=%u pitch=%u\n",
        ZB_GET(c39_n),ZB_GET(c39_fail),ZB_GET(c39_half),ZB_GET(c39_alpha),ZB_GET(c39_color),ZB_GET(c39_mapped),
        ZB_GET(c39_exact),ZB_GET(c39_locked),ZB_GET(c39_dest),ZB_GET(c39_pairs),ZB_GET(c39_sid),ZB_GET(c39_kind),
        ZB_GET(c39_w),ZB_GET(c39_h),ZB_GET(c39_pitch));''')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

