/* A full screen destination need not have a full screen source texture.
 * Capture post-filter, in-place Sover from just one synchronous polygon.
 * Never infer a missing texel from UVs or combine different frame serials.
 * c23_gate protects the three surfaces and the c75 row scratch space. */
static unsigned c87_owner,c87_tested,c87_armed,c87_incomplete,c87_misses;
static unsigned c87_submits,c87_whole,c87_mixed,c87_cpu,c87_invalid,c87_skip_scale;
static unsigned c87_phase,c87_attempts[5],c87_jobs[5],c87_peak,c87_complete_rows;
static uint64_t c87_then;
static int c87_bounds(const struct c40_vertex *v,unsigned n){
    if(!v || n!=4)return 0;
    unsigned seen=0;
    for(unsigned i=0;i<4;i++){
        float x=v[i].x,y=v[i].y;
        if(v[i].w!=1 || !(x>=-8192 && x<=8192 && y>=-8192 && y<=8192) ||
           (x>0.5f && x<827.5f) || (y>0.5f && y<1791.5f))return 0;
        seen|=1u<<((x>414)+2*(y>896));
    }
    return seen==15;
}
static int c87_open(struct c50_tag *t,const struct c40_vertex *v,unsigned n){
    unsigned p=ZB_GET(c76_held);
    if(p<2 || p>4 || !t->desktop || !t->task || !t->polygon ||
       !t->sid || !t->serial || !t->base || t->base+3328*1792<t->base ||
       !c23_window() || ZB_GET(c41_on))return 0;
    ZB_ADD(c87_tested);
    if(!c87_bounds(v,n) || !zb_lock(&c23_gate))return 0;
    if(c87_attempts[p]>=6 || c87_jobs[p]>=(p==4?2:1) ||
       (p<4 && c72_full>=2) || c23_time()<ZB_GET(c24_touch_until) ||
       !c23_collect() || !c72_allowed(1) || p!=ZB_GET(c76_held) ||
       !c41_check(t->base,0) || c41_sid!=t->sid || c41_serial!=t->serial){
        ZB_SET(c23_gate,0);return 0;
    }
    c74_saved=0;c23_count=0;
    c87_attempts[p]++;c87_armed++;c87_phase=p;c87_then=c23_time();
    memset(c75_rows,0,sizeof(c75_rows));
    ZB_SET(c87_owner,t->polygon);
    return 1;
}
static void c87_replay(struct c75_row *row,uint32_t *base,unsigned y){
    for(unsigned j=0;j<row->count;j++){
        struct c75_run r=row->run[j];
        unsigned pos=y*832+r.x;
        if(memcmp(base+pos,c23_base+pos,4*r.n)){ZB_ADD(c87_invalid);continue;}
        zf_over((const void *)(c23_src+pos),(const void *)(c23_base+pos),(void *)(base+pos),r.n);
        C76_ADD(c87_cpu,r.n);
    }
    row->count=0;
}
static int c87_span(uint32_t *dst,const uint32_t *bg,const uint32_t *fg,unsigned long n){
    const struct c50_tag *t=&c50_current;
    if(!t->polygon || t->polygon!=ZB_GET(c87_owner) || !t->desktop ||
       !dst || !fg || !n || n>828 || dst!=bg)return 0;
    uintptr_t off=(uintptr_t)dst-t->base,src=(uintptr_t)fg;
    if(off>=3328*1792 || (off&3) || off%3328+4*n>3312)return 0;
    unsigned x=off%3328/4,y=off/3328;
    struct c75_row *row=c75_rows+y;
    if(!zb_lock(&row->lock)){ZB_ADD(c87_misses);return 0;}
    int used=0;
    for(unsigned j=0;j<row->count;j++){
        struct c75_run r=row->run[j];
        if(x<r.x+r.n && x+n>r.x){
            c87_replay(row,(uint32_t *)t->base,y);
            goto done;
        }
    }
    if(row->count>=8 || src+4*n<src || (src<t->base+3328*1792 && src+4*n>t->base))goto done;
    unsigned pos=y*832+x;
    memcpy(c23_src+pos,fg,n*4);
    memcpy(c23_base+pos,bg,n*4);
    row->run[row->count++]=(struct c75_run){x,n,c23_overlap(c23_src+pos,c23_base+pos,n)};
    used=1;
done:
    ZB_SET(row->lock,0);return used;
}
static void c87_finish(struct c50_tag t){
    ZB_SET(c87_owner,0);
    uint32_t *base=(uint32_t *)t.base;
    unsigned covered=0,mixed=0,runs=0,rows=0;
    int valid=0;
    for(unsigned y=0;y<1792;y++){
        struct c75_row *row=c75_rows+y;
        unsigned count=0;
        for(unsigned j=0;j<row->count;j++){
            count+=row->run[j].n;mixed+=row->run[j].mixed;runs++;
        }
        if(count==828)rows++;
        covered+=count;
    }
    if(rows>c87_complete_rows)c87_complete_rows=rows;
    if(covered>c87_peak)c87_peak=covered;
    if(!covered){c87_incomplete++;goto done;}
    if(!c41_check(t.base,1)){c87_invalid++;goto done;}
    if(rows!=1792 || !mixed || c87_phase!=ZB_GET(c76_held)){
        c87_incomplete++;goto replay;
    }
    for(unsigned y=0;y<1792;y++){
        unsigned i=832*y;
        if(memcmp(base+i,c23_base+i,3312)){c87_invalid++;goto replay;}
        memset(c23_src+i+828,0,16);memset(c23_base+i+828,0,16);
    }
    if(!c72_begin(c87_phase==4,828,1792,1))goto replay;
    c87_jobs[c87_phase]++;c87_submits++;
    c41_try++;c41_geom++;c41_valid++;c41_mixed++;c41_jobs++;
    c72_rect++;c72_candidate++;c72_mixed++;
    c23_groups[c87_phase==4].sources+=2;c23_groups[c87_phase==4].pairs++;
    c23_issue(NULL);valid=c23_accept();
    if(!valid){
        if(!c41_check(t.base,1)){c87_invalid++;goto done;}
        goto replay;
    }
    c41_ok++;c72_checked++;c52_area+=828*1792;
    c41_elapsed=(unsigned)(c23_time()-c87_then);
    if(c41_elapsed>c72_peak)c72_peak=c41_elapsed;
    if(!c41_check(t.base,1)){c41_changed++;c87_invalid++;goto done;}
    for(unsigned y=0;y<1792;y++){
        if(memcmp(base+y*832,c23_base+y*832,3312)){c87_invalid++;goto replay;}
    }
    for(unsigned y=0;y<1792;y++)memcpy(base+832*y,c23_dst+832*y,3312);
    c87_whole++;c87_mixed+=mixed;c41_whole++;c52_complete++;c72_whole++;
    c41_hits+=runs;c41_pixels+=covered;c72_used+=covered;c73_over+=covered;
    for(unsigned y=0;y<1792;y++)if(memcmp(base+832*y,c23_dst+832*y,3312))goto done;
    c41_equal++;c72_equal++;
    goto done;
replay:
    for(unsigned y=0;y<1792;y++)if(c75_rows[y].count)c87_replay(c75_rows+y,base,y);
done:
    ZB_SET(c23_gate,0);
}
static void c87_dump(void){
    say("manet-z87p: tested=%u armed=%u incomplete=%u busy=%u sent=%u whole=%u mixed=%u cpu=%u invalid=%u peak=%u rows=%u scale_skip=%u\n",
        c87_tested,c87_armed,c87_incomplete,c87_misses,c87_submits,c87_whole,c87_mixed,
        c87_cpu,c87_invalid,c87_peak,c87_complete_rows,c87_skip_scale);
}
