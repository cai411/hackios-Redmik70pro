"""Limit blocking submission during initial presentation and reuse audited
color matrix results on a right swipe in a separate bounded table."""
from pathlib import Path
import runpy
def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z93-routing.py'))['attach'](parts)
    def edit(key,a,b):
        k='manet-z'+key+'.inc'
        if parts[k].count(a.encode())!=1:raise ValueError((k,a))
        parts[k]=parts[k].replace(a.encode(),b.encode())
    matrix=parts['manet-z59-cache.inc'].decode()
    block=matrix[matrix.index('static struct c59_entry c59_entries'):matrix.index('static _Thread_local struct')]
    block=block.replace('c59_','c94_').replace('c94_entry ','c59_entry ').replace('c94_fn','c59_fn')
    block=block.replace('typedef void (*c59_fn)(uint32_t *,const uint32_t *,unsigned long,const float *);\n','')
    block=block.replace('[1024]','[256]').replace('>>22','>>24').replace('j==4095','j==2047').replace('c94_hits)<512','c94_hits)<384')
    edit('59-cache','static void c59_dump(void){',block+r'''static void c59_dump(void){
    say("manet-z94m: trials=%u hits=%u pixels=%u busy=%u stop=%u audits=%u bad=%u\n",
        c94_trials,c94_hits,c94_pixels,c94_busy,c94_stop,c94_audits,c94_bad);''')
    edit('16e-render','    else c28_matrix_impl(dst,src,n,m);','''    else if(c50_current.phase76==3 && ZB_GET(c76_held)==3 && n>=96 && n<=256 &&
            !ZB_GET(zc_reject[5]) && c23_window() && !ZB_GET(c94_stop))
        c94_matrix(dst,src,n,m,c28_matrix_impl);
    else c28_matrix_impl(dst,src,n,m);''')
    edit('76-live','static unsigned c76_owner,c76_count,c76_lo,c76_hi;', '''static unsigned c76_owner,c76_count,c76_lo,c76_hi;
enum { C94_LIMIT=240*C76_W };
static unsigned c94_limit,c94_clipped,c94_recover[5],c94_fast[5],c94_limits,c94_packets;
static int c94_ready(unsigned p,unsigned peak){
    return peak<=3000 || (peak<=8000 && c94_fast[p]>=2);
}
static void c94_result(unsigned p,int ok,unsigned elapsed){
    c94_fast[p]=ok && elapsed<=2000?c94_fast[p]+1:0;
}''')
    edit('76-live',' && s->peak<=3000;', ' && c94_ready(p,s->peak);')
    edit('76-live','    c90_start(t,p,(unsigned)now,pair);','''    /* c56_base is 16.667 ms before touch. Only bound staging for
     * the first 360 ms. Overflow rows follow the existing render path. */
    c94_limit=p==4 && upstream && now>=at && now-at<376667 ? C94_LIMIT : C76_W*CA23_HEIGHT;
    c94_clipped=0;
    if(pair && s->peak>3000)c94_recover[p]++;
    c90_start(t,p,(unsigned)now,pair);''')
    edit('76-live','    unsigned mixed=c23_overlap(fg+l,bg+l,h-l);','''    if(ZB_GET(c76_count)+h-l>c94_limit){
        if(!ZB_GET(c94_clipped))ZB_SET(c94_clipped,1);
        goto out;
    }
    unsigned mixed=c23_overlap(fg+l,bg+l,h-l);''')
    edit('76-live','        if(pos+h-l>C76_W*CA23_HEIGHT)goto out;','''        if(pos+h-l>c94_limit){ZB_SET(c94_clipped,1);goto out;}''')
    edit('76-live','        s->us+=c23_elapsed;', '''        if(c94_limit==C94_LIMIT){
            c94_packets++;if(ZB_GET(c94_clipped))c94_limits++;
        }
        c94_result(t.phase76,ok,c23_elapsed);
        s->us+=c23_elapsed;''')
    edit('76-live','    c89_dump();c90_dump();',r'''    c89_dump();c90_dump();
    say("manet-z94: early=%u clipped=%u left=%u right=%u down=%u\n",
        c94_packets,c94_limits,c94_recover[2],c94_recover[3],c94_recover[4]);''')
    return parts
