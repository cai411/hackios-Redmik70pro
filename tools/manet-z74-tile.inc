/* Only admit an integral subrectangle whose transform addresses exactly the
 * same texel at all four corners. Pixel centres stay well inside each cell.
 * The kernel still computes the entire surface. Live writes are clipped to
 * both the current rectangle and the rasterizer's actual span. */
struct c74_rect { unsigned l,t,r,b; };
static int c74_tile(const struct c40_vertex *v,const uint8_t *sw,struct c74_rect *out){
    unsigned l=828,t=1792,r=0,b=0;
    for(unsigned i=0;i<4;i++){
        float x=v[i].x,y=v[i].y;
        if(!(v[i].w==1 && x>=0 && y>=0 && x<=828 && y<=1792) ||
           x!=(unsigned)x || y!=(unsigned)y)return 0;
        float u=__builtin_fmaf(v[i].uv[0],c40_float(sw+0x60),c40_float(sw+0x68));
        float w=__builtin_fmaf(v[i].uv[1],c40_float(sw+0x64),c40_float(sw+0x6c));
        if(!(__builtin_fabs(u*828.-x)<0.001 && __builtin_fabs(w*1792.-y)<0.001))return 0;
        if(x<l)l=x;if(x>r)r=x;if(y<t)t=y;if(y>b)b=y;
    }
    if(l>=r || t>=b || (r-l)*(b-t)==828*1792)return 0;
    unsigned seen=0;
    for(unsigned i=0;i<4;i++){
        if((v[i].x!=l && v[i].x!=r) || (v[i].y!=t && v[i].y!=b))return 0;
        seen|=1u<<((v[i].x==r)+2*(v[i].y==b));
    }
    if(seen!=15)return 0;
    *out=(struct c74_rect){l,t,r,b};
    return 1;
}
static struct c74_rect c74_cur,c74_prev[16];
static unsigned c74_n,c74_token,c74_before,c74_serial,c74_group,c74_seq,c74_sid;
static unsigned c74_tiles,c74_fresh,c74_reuse,c74_seen,c74_used,c74_equal,c74_peak,c74_miss,c74_busy;
static uint64_t c74_when;
static int c74_contains(unsigned x,unsigned y,unsigned n){
    return !c74_n || (x>=c74_cur.l && x+n<=c74_cur.r && y>=c74_cur.t && y<c74_cur.b);
}
static void c74_open(struct c74_rect rect,unsigned serial){
    c74_token=c40_token;c74_serial=serial;c74_before=c41_count;
    c74_seq=c23_seq;c74_group=ZB_GET(zc_group);c74_sid=c41_sid;
    c74_cur=rect;c74_prev[c74_n++]=rect;
    c74_seen+=(rect.r-rect.l)*(rect.b-rect.t);
}
static int c74_resume(const uint8_t *ctx,uintptr_t src,uintptr_t pitch,unsigned serial,
                      struct c74_rect rect){
    if(!zb_lock(&c23_gate)){ZB_ADD(c74_busy);return 0;}
    int ok=c74_saved && c74_n && c74_n<16 && c40_token && c40_token==c74_token+1 &&
           c23_window() && !c23_pending && c74_group==ZB_GET(zc_group) && c74_seq==c23_seq &&
           c23_time()-c74_when<=33334 && src==c44_source && pitch==c44_stride &&
           serial==c74_serial && c74_sid==c41_sid &&
           (c41_base==c40_ptr(ctx+0xa38) || c41_base==c40_ptr(ctx+0xa40)) &&
           c41_check(c41_base,1);
    c74_saved=0;
    for(unsigned j=0;ok && j<c74_n;j++){
        struct c74_rect old=c74_prev[j];
        if(old.l<rect.r && rect.l<old.r && old.t<rect.b && rect.t<old.b)ok=0;
    }
    if(!ok){ZB_SET(c23_gate,0);return 0;}
    c74_open(rect,serial);
    ZB_ADD(c74_reuse);ZB_SET(c41_on,1);return 1;
}
static void c74_finish(void){
    unsigned used=c41_count-c74_before;
    c74_used+=used;c72_used+=used;
    if(c41_count>c74_peak)c74_peak=c41_count;
    if(!c41_check(c41_base,1)){ZB_ADD(c41_changed);return;}
    c74_saved=1;
    unsigned w=c74_cur.r-c74_cur.l,h=c74_cur.b-c74_cur.t;
    if(used!=w*h)return;
    for(unsigned y=c74_cur.t;y<c74_cur.b;y++){
        if(memcmp((const void *)(c41_base+3328*y+4*c74_cur.l),c23_dst+y*832+c74_cur.l,4*w))return;
    }
    c74_equal++;
    if(c41_count==828*1792){
        c74_saved=0;c72_whole++;ZB_ADD(c41_whole);ZB_ADD(c52_complete);
        for(unsigned y=0;y<1792;y++)
            if(memcmp((const void *)(c41_base+3328*y),c23_dst+y*832,3312))return;
        c72_equal++;ZB_ADD(c41_equal);
    }
}
static void c74_dump(void){
    say("manet-z74: tiles=%u fresh=%u reuse=%u area=%u used=%u equal=%u peak=%u misses=%u busy=%u\n",
        c74_tiles,c74_fresh,c74_reuse,c74_seen,c74_used,c74_equal,c74_peak,c74_miss,c74_busy);
}
