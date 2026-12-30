/* Same polygon only. zc_ref10 joins the scanline workers before c41_finish.
 * Retain disjoint source-over spans in owned memory, never a borrowed foreground
 * pointer. Write only those spans back before returning to the CA caller. */
struct c75_run { unsigned short x,n,mixed; };
struct c75_row { unsigned lock,count; struct c75_run run[8]; };
static struct c75_row c75_rows[1792];
static unsigned c75_active,c75_started,c75_submits,c75_success,c75_fallback,c75_abandon;
static unsigned c75_spans,c75_used,c75_mixed,c75_changed,c75_bg,c75_wrong,c75_conflict,c75_busy;
static uint64_t c75_start;
static void c44_mark(uintptr_t,unsigned);
static void c75_cpu(unsigned y,struct c75_row *line){
    for(unsigned i=0;i<line->count;i++){
        struct c75_run r=line->run[i];
        unsigned a=y*832+r.x;
        uint32_t *d=(uint32_t *)c41_base+a;
        if(memcmp(d,c23_base+a,r.n*4)){ZB_ADD(c75_abandon);continue;}
        zf_over((const uint8_t *)(c23_src+a),(const uint8_t *)(c23_base+a),(uint8_t *)d,r.n);
        ZB_ADD(c75_fallback);
    }
    line->count=0;
}
static int c75_capture(uint32_t *dst,const uint32_t *bg,const uint32_t *fg,unsigned long n){
    if(!dst || !fg || dst!=bg || !n || n>828)return 0;
    uintptr_t off=(uintptr_t)dst-c41_base;
    if(off>=1792*3328 || off%4 || off%3328+n*4>3312)return 0;
    unsigned x=off%3328/4,y=off/3328;
    if(!c74_contains(x,y,n))return 0;
    struct c75_row *line=c75_rows+y;
    if(!zb_lock(&line->lock)){ZB_ADD(c75_busy);return 0;}
    int ok=0;
    for(unsigned i=0;i<line->count;i++){
        struct c75_run a=line->run[i];
        if(a.x<x+n && a.x+a.n>x){
            ZB_ADD(c75_conflict);c75_cpu(y,line);goto end;
        }
    }
    if(c40_token!=c74_token || !c40_token){ZB_ADD(c75_wrong);goto end;}
    if(line->count==8 || (uintptr_t)fg+4*n<(uintptr_t)fg ||
       ((uintptr_t)fg<c41_base+1792*3328 && (uintptr_t)fg+4*n>c41_base))goto end;
    unsigned pos=y*832+x;
    if(memcmp(c23_base+pos,bg,n*4)){ZB_ADD(c75_bg);goto end;}
    if(memcmp(c23_src+pos,fg,n*4)){
        memcpy(c23_src+pos,fg,n*4);ZB_ADD(c75_changed);
    }
    line->run[line->count++]=(struct c75_run){x,(unsigned)n,c23_overlap(fg,bg,n)};
    ok=1;
end:
    ZB_SET(line->lock,0);return ok;
}
static int c75_finish(void){
    ZB_SET(c75_active,0);
    c75_submits++;
    c23_issue(NULL);
    int valid=c23_accept();
    if(valid){
        c41_ok++;c52_area+=828*1792;c72_checked++;
        c41_elapsed=(unsigned)(c23_time()-c75_start);
        if(c41_elapsed>c72_peak)c72_peak=c41_elapsed;
    }
    if(!c41_check(c41_base,1)){
        c75_abandon++;return 0;
    }
    for(unsigned y=c74_cur.t;y<c74_cur.b;y++){
        struct c75_row *line=c75_rows+y;
        if(!valid){c75_cpu(y,line);continue;}
        for(unsigned i=0;i<line->count;i++){
            struct c75_run r=line->run[i];unsigned a=y*832+r.x;
            uint32_t *d=(uint32_t *)c41_base+a;
            if(memcmp(d,c23_base+a,r.n*4)){c75_abandon++;continue;}
            memcpy(d,c23_dst+a,r.n*4);
            c75_used+=r.n;c75_mixed+=r.mixed;c75_spans++;
            c73_over+=r.n;c73_mix_used+=r.mixed!=0;c41_hits++;c41_pixels+=r.n;
            c44_mark(4*a,r.n);
        }
    }
    if(valid){c75_success++;c74_seq=c23_seq;c74_when=c23_time();}
    return valid;
}
static void c75_dump(void){
    say("manet-z75: started=%u submitted=%u ok=%u fallback=%u abandon=%u spans=%u used=%u mixed=%u changed=%u bg=%u wrong=%u conflict=%u busy=%u\n",
        c75_started,c75_submits,c75_success,c75_fallback,c75_abandon,c75_spans,
        c75_used,c75_mixed,c75_changed,c75_bg,c75_wrong,c75_conflict,c75_busy);
}
