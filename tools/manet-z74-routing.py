"""Reuse a validated GPU pair only for adjacent disjoint identity tiles."""
from pathlib import Path
def attach(parts):
    def edit(name,a,b):
        k='manet-z'+name+'.inc'
        if parts[k].count(a.encode())!=1:raise ValueError((k,a))
        parts[k]=parts[k].replace(a.encode(),b.encode())
    # Every other owner of the packet workspace invalidates the continuation.
    for key in list(parts):
        if key.endswith('.inc'):
            parts[key]=parts[key].replace(b'zb_lock(&c23_gate)',b'c74_lock()')
    edit('23-client','static unsigned c23_active,',"""static unsigned c74_saved;
static int c74_lock(void){
    if(!zb_lock(&c23_gate))return 0;
    c74_saved=0;return 1;
}
static unsigned c23_active,""")
    parts['manet-z74-tile.inc']=Path(__file__).with_name('manet-z74-tile.inc').read_bytes()
    k='41-plane'
    edit(k,'static int c53_issue(', '#include "manet-z74-tile.inc"\nstatic int c53_issue(')
    edit(k,'const struct c73_plan *map){','const struct c73_plan *map,const struct c74_rect *tile){')
    edit('53-operand','0,0,c40_token,NULL);','0,0,c40_token,NULL,NULL);')
    edit(k,'    ZB_SET(c41_on,1);',"""    c74_n=0;
    if(tile){c74_fresh++;c74_when=c23_time();c74_open(*tile,serial);}
    ZB_SET(c41_on,1);""")
    edit(k,'    if(!projected){',"""    struct c74_rect tile;
    int split=!projected && panel && !clip[0] && !clip[1] && clip[2]==828 && clip[3]==1792 &&
              c74_tile(v,sw,&tile);
    if(split)ZB_ADD(c74_tiles);
    if(!projected && !split){""")
    edit(k,'    return c53_issue(ctx,src,pitch,w,h,x,y0,l,top,rw,rh,rp,sid,serial,0,projected?&plan:NULL);',"""    if(split){
        if(c74_resume(ctx,src,pitch,serial,tile))return 1;
        if((tile.r-tile.l)*(tile.b-tile.t)<828*1792/2){ZB_ADD(c74_miss);return 0;}
    }
    return c53_issue(ctx,src,pitch,w,h,x,y0,l,top,rw,rh,rp,sid,serial,0,projected?&plan:NULL,split?&tile:NULL);""")
    edit(k,'    const uint8_t *info=(const uint8_t *)c40_ptr(sd);',"""    if(!c74_contains(x,y,n))goto end;
    const uint8_t *info=(const uint8_t *)c40_ptr(sd);""")
    edit(k,'    if(y<c52_y ||', '    if(!c74_contains(x,y,n))goto end;\n    if(y<c52_y ||')
    edit('46-nearest','    if(c40_ptr(info)!=c44_source', '    if(!c74_contains(x,y,n))goto unlock;\n    if(c40_ptr(info)!=c44_source')
    edit(k,'    if(c41_count==c52_w*c52_h)ZB_ADD(c52_complete);',"""    if(c74_n){
        c74_finish();
        ZB_SET(c41_gate,0);ZB_SET(c23_gate,0);return;
    }
    if(c41_count==c52_w*c52_h)ZB_ADD(c52_complete);""")
    edit(k,'    c73_dump();','    c73_dump();c74_dump();')
    return parts
