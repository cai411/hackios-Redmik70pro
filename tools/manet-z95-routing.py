"""Select recurring texture rows for the pull-down. Isolate the two
horizontal matrix caches and reserve left-swipe pairs for real overlap."""
from pathlib import Path
import runpy
def attach(parts):
    t=Path(__file__).parent
    parts=runpy.run_path(str(t/'manet-z94-routing.py'))['attach'](parts)
    def edit(key,a,b):
        k='manet-z'+key+'.inc'
        if parts[k].count(a.encode())!=1:raise ValueError((k,a))
        parts[k]=parts[k].replace(a.encode(),b.encode())
    parts['manet-z95-select.inc']=(t/'manet-z95-select.inc').read_bytes()
    edit('82-sample','static int c78_sample(', '#include "manet-z95-select.inc"\nstatic int c78_sample(')
    edit('82-sample','    if(g!=ZB_GET(c79_phase[mask])', '''    int rank=g==4 && !mask;
    if(g!=ZB_GET(c79_phase[mask])''')
    edit('82-sample','        struct c79_hint *h=c79_hint+(tag>>26);','''        if(rank){
            /* Deterministic row sampling before admission. Once a strip is
             * resident, its candidate lookups are never subsampled. */
            if((z22_word(sd+60)>>16)&3)return 0;
            if(k==0 && sd[48]!=5)return 0;
        }else{
        struct c79_hint *h=c79_hint+(tag>>26);''')
    edit('82-sample','        if(h->seen>4 && (++c79_tick[mask]&63))return 0;',
        '        if(h->seen>4 && (++c79_tick[mask]&63))return 0;\n        }')
    edit('82-sample','    unsigned geometry=0,changed=0;', '    unsigned geometry=0,changed=0,covered=0;')
    edit('82-sample','''        if(!l->ready || l->phase!=g || l->kind!=k || n!=l->strip.n ||
           memcmp(&v.key,&l->strip.key,sizeof(v.key)))continue;''','''        if(!l->ready || l->phase!=g)continue;
        if(rank){
            if(!c95_geometry(l,&v,k,n))continue;
        }else if(l->kind!=k || n!=l->strip.n || memcmp(&v.key,&l->strip.key,sizeof(v.key)))continue;''')
    edit('82-sample','        if(row>=0){','''        if(rank && row<0)c95.grid++;
        if(row>=0){
            covered=1;''')
    edit('82-sample','    uint64_t now=c23_time();','''    if(rank){
        if(covered){c95.covered++;goto end;}
        if(!c95_repeated(&v,k,n,c50_current.polygon))goto end;
    }
    uint64_t now=c23_time();''')
    edit('82-sample','    if(mask)c78_mask_snapshot','    if(rank)c95.selected++;\n    if(mask)c78_mask_snapshot')
    edit('82-sample','static void c78_dump(void){','static void c78_dump(void){\n    c95_dump();')
    mat=parts['manet-z59-cache.inc'].decode()
    block=mat[mat.index('static struct c59_entry c94_entries'):mat.index('static void c59_dump(')]
    edit('59-cache','static void c59_dump(void){',block.replace('c94_','c95_')+r'''static void c59_dump(void){
    say("manet-z95m: trials=%u hits=%u pixels=%u busy=%u stop=%u audits=%u bad=%u\n",
        c95_trials,c95_hits,c95_pixels,c95_busy,c95_stop,c95_audits,c95_bad);''')
    edit('16e-render','    else c28_matrix_impl(dst,src,n,m);','''    else if(c50_current.phase76==2 && ZB_GET(c76_held)==2 && n>=96 && n<=256 &&
            !ZB_GET(zc_reject[5]) && c23_window() && !ZB_GET(c95_stop))
        c95_matrix(dst,src,n,m,c28_matrix_impl);
    else c28_matrix_impl(dst,src,n,m);''')
    edit('91-rows','    for(unsigned y=a>0?', '''    /* Bounding-box intersections are admission hints only. The live
     * coordinates and bytes are still rechecked for every staged run. */
    unsigned needed=c90_last.phase==2?2048:1;
    for(unsigned y=a>0?''')
    edit('91-rows','            if(q.x<r && q.x+q.n>l)return 1;', '''            if(q.x<r && q.x+q.n>l){
                if(needed==1)return 1;
                unsigned lo=l>q.x?(unsigned)l:q.x;
                unsigned hi=r<q.x+q.n?(unsigned)r+((float)(unsigned)r<r):q.x+q.n;
                if(hi>lo && hi-lo>=needed)return 1;
                if(hi>lo)needed-=hi-lo;
            }''')
    return parts
