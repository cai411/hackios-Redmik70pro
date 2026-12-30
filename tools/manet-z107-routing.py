"""24B119 BGRA samplers ignore the fourth argument. Keep passing it to the
native reference and keep every existing source, geometry and output check."""
from pathlib import Path
import runpy


def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z106-routing.py'))['attach'](parts)
    def edit(part, old, new):
        key='manet-z'+part+'.inc'
        if parts[key].count(old.encode())!=1:raise ValueError((key,old))
        parts[key]=parts[key].replace(old.encode(),new.encode())
    sample='82-sample'
    render='16e-render'
    # All selection statistics use the existing texture-owner lock.
    anchor='static int c106_candidate('
    edit(sample,anchor,'''static struct {
    unsigned tested,flagged,step,x,small,phase,bounds,eligible,selected_flag,project;
} c107p;
'''+anchor)
    edit(sample,'''    if(flags || (k!=1 && k!=2) || n!=256 || a->dx!=65536 || a->x<32768 ||
       (a->x&65535)!=32768 || a->h<193 || !(v->qy&255) || v->y<32768)return 0;
    unsigned x=(unsigned)a->x>>16,y=v->qy>>8;
    return x+256+(k==1)<=a->w && y+1<a->h;''','''    if((k!=1 && k!=2) || n!=256)return 0;
    c107p.tested++;if(flags)c107p.flagged++;
    if(a->dx!=65536){c107p.step++;return 0;}
    if(a->x<32768 || (a->x&65535)!=32768){c107p.x++;return 0;}
    if(a->h<193){c107p.small++;return 0;}
    if(!(v->qy&255) || v->y<32768){c107p.phase++;return 0;}
    unsigned x=(unsigned)a->x>>16,y=v->qy>>8;
    if(x+256+(k==1)>a->w || y+1>=a->h){c107p.bounds++;return 0;}
    c107p.eligible++;return 1;''')
    edit(sample,'    if(flags || (v->qy&255)!=p->io.y0', '''    /* Only k1 and k2 can have a packed lane. c95_geometry has
     * already checked the same kind and the complete horizontal key. */
    (void)flags;
    if((v->qy&255)!=p->io.y0''')
    edit(sample,'        if(packed)c106_selected++;',
                '        if(packed){c106_selected++;c107p.selected_flag=!!flags;}')
    # The first projected texture in z106 went stale on all 246 hits.
    # Give k1/k2 a second window, then allow all formats to compete.
    anchor='        else if(now>=c106_wait && now-c106_wait<100000){c106_defer++;goto end;}'
    edit(sample,anchor,anchor+'''
        else if(!k && now>=c106_wait && now-c106_wait<200000){c107p.project++;goto end;}''')
    anchor='static void c106_dump(void){'
    edit(sample,anchor,anchor+r'''
    say("manet-z107p: tested=%u flagged=%u step=%u x=%u small=%u phase=%u bounds=%u eligible=%u selected_flag=%u project=%u\n",
        c107p.tested,c107p.flagged,c107p.step,c107p.x,c107p.small,c107p.phase,
        c107p.bounds,c107p.eligible,c107p.selected_flag,c107p.project);''')
    # Only sample reasons once in 64 calls per worker. The native and copy
    # totals themselves are exact. No flag value or producer address is logged.
    anchor='static unsigned c106_copy_bad;'
    edit(render,anchor,anchor+'''
static _Thread_local unsigned c107_tick;
static struct {
    unsigned total,flagged,step,x,y,center,view,bounds,accepted;
    unsigned checked_nonzero,copied_nonzero;
} c107;''')
    edit(render,'''    if((k!=1 && k!=2) || n!=256 || !sd || !dst || flags ||
       z22_word(sd+56)!=65536 || (z22_word(sd+52)&65535)!=32768 ||
       (z22_word(sd+60)&65535)!=32768 || ZB_GET(c76_held)!=4 ||
       !c23_window()''','''    if((k!=1 && k!=2) || n!=256 || !sd || !dst || ZB_GET(c76_held)!=4)return 0;
    int probe=!(c107_tick++&63u);
    if(probe){ZB_ADD(c107.total);if(flags)ZB_ADD(c107.flagged);}
    if(z22_word(sd+56)!=65536){if(probe)ZB_ADD(c107.step);return 0;}
    if((z22_word(sd+52)&65535)!=32768){if(probe)ZB_ADD(c107.x);return 0;}
    if((z22_word(sd+60)&65535)!=32768){if(probe)ZB_ADD(c107.y);return 0;}
    if(probe)ZB_ADD(c107.center);
    if(!c23_window()''')
    edit(render,'v.key.dx!=65536 || (v.key.x&65535)!=32768 || (v.y&65535)!=32768)return 0;',
         '''v.key.dx!=65536 || (v.key.x&65535)!=32768 || (v.y&65535)!=32768){
        if(probe)ZB_ADD(c107.view);return 0;
    }''')
    edit(render,'(k==1 && (x+n==v.key.w || y+1==v.key.h)))return 0;',
         '''(k==1 && (x+n==v.key.w || y+1==v.key.h))){
        if(probe)ZB_ADD(c107.bounds);return 0;
    }
    if(probe)ZB_ADD(c107.accepted);''')
    edit(render,'        if(memcmp(dst,row,1024)){','''        if(flags)ZB_ADD(c107.checked_nonzero);
        if(memcmp(dst,row,1024)){''')
    edit(render,'        ZB_ADD(s->copied);','''        ZB_ADD(s->copied);
        if(flags)ZB_ADD(c107.copied_nonzero);''')
    anchor='    unsigned rows=0,misses=0;'
    edit(render,anchor,r'''    say("manet-z107: total=%u flagged=%u step=%u x=%u y=%u center=%u view=%u bounds=%u accepted=%u\n",
        ZB_GET(c107.total),ZB_GET(c107.flagged),ZB_GET(c107.step),ZB_GET(c107.x),ZB_GET(c107.y),
        ZB_GET(c107.center),ZB_GET(c107.view),ZB_GET(c107.bounds),ZB_GET(c107.accepted));
    unsigned checks107=ZB_GET(c107.checked_nonzero),copied107=ZB_GET(c107.copied_nonzero);
    say("manet-z107c: flagged=%u checks=%u copied=%u\n",checks107+copied107,checks107,copied107);
'''+anchor)
    return parts
