/* A past, post-sampling foreground is a prediction only. It can never
 * authorize a write. The live Sover operands are checked by c41_consume.
 * No sampler pointer or RenderState survives its polygon. */
enum { C53_SMALL=65536, C53_SLOTS=8 };
struct c53_entry {
    uint32_t *pixels;
    unsigned w,h,fmt,mask,mode,kind,valid;
    uint64_t stamp;
};
static struct c53_entry c53_cache[C53_SLOTS+1];
static struct {
    struct c53_entry *e;
    const uint8_t *ctx;
    unsigned l,t,token,ready,gate;
    unsigned row[1792],count[1792],mixed[1792];
    uint64_t bits[1792][13];
} c53;
static unsigned c53_seen[4],c53_calls[4],c53_geometry,c53_repeat,c53_sent,c53_saved,c53_miss,c53_busy;
static unsigned c53_fmt1,c53_unknown,c53_off,c53_uniform,c53_reject,c53_solid;
/* Multi-input polygons may not match the first texture or the four
 * vertices. Retain only a dense rectangle from real destination writes.
 * A hole, shorter row or shifted start separates runs. */
static struct c53_entry c55_plane;
static unsigned c55_left[1792],c55_right[1792],c55_x,c55_y;
static unsigned c55_opened,c55_empty,c55_sparse,c55_small,c55_clear,c55_kept;
static unsigned c55_rows,c55_area,c55_peak,c55_seen,c55_jobs,c55_adopt;
static int c55_open(const uint8_t *ctx,unsigned fmt,unsigned mask,unsigned mode,unsigned kind){
    ZB_ADD(c53_geometry);
    if(!zb_lock(&c53.gate)){ZB_ADD(c53_busy);return 0;}
    struct c53_entry *e=&c55_plane;
    if(!e->pixels)e->pixels=calloc(828*1792,4);
    if(!e->pixels){ZB_SET(c53.gate,0);return 0;}
    ZB_ADD(c55_opened);
    c53.ready=e->valid && e->fmt==fmt && e->mask==mask && e->mode==mode &&
        e->kind==kind && c23_time()-e->stamp<=250000;
    if(c53.ready)ZB_ADD(c53_repeat);
    e->valid=0;e->fmt=fmt;e->mask=mask;e->mode=mode;e->kind=kind;
    c53.e=e;c53.ctx=ctx;c53.l=c55_x;c53.t=c55_y;
    memset(c53.count,0,sizeof(c53.count));
    ZB_SET(c53.token,c40_token);return 1;
}
static void c55_close(void){
    struct c53_entry *e=&c55_plane;
    unsigned best=0,l=0,t=0,w=0,h=0,start=0,rows=0,mixed=0,peak=0;
    for(unsigned y=0;y<1792;y++){
        unsigned n=c53.count[y];
        if(!n){start=y+1;mixed=0;continue;}
        rows++;c55_seen+=n;
        if(c55_right[y]-c55_left[y]!=n){start=y+1;mixed=0;continue;}
        if(y>start && (c55_left[y]!=c55_left[start] || n!=c53.count[start])){
            start=y;mixed=0;
        }
        mixed|=c53.mixed[y];
        unsigned a=(y+1-start)*n;
        if(a>peak)peak=a;
        if(mixed && a>best){best=a;l=c55_left[y];t=start;w=n;h=y+1-start;}
    }
    c55_rows+=rows;if(peak>c55_peak)c55_peak=peak;
    if(!rows){c55_empty++;c53_miss++;return;}
    if(!peak){c55_sparse++;c53_miss++;return;}
    if(peak<1024 || (best && best<1024)){c55_small++;c53_miss++;return;}
    if(!best){c55_clear++;c53_reject++;return;}
    /* Compact towards lower addresses only after synchronous workers finish. */
    for(unsigned y=0;y<h;y++)memmove(e->pixels+w*y,e->pixels+828*(t+y)+l,4*w);
    c55_kept++;c55_area+=best;c53_saved++;c55_x=l;c55_y=t;
    e->w=w;e->h=h;e->stamp=c23_time();e->valid=1;
}
static int c53_open(const uint8_t *s,const struct c40_vertex *v,unsigned n){
    if(!c40_token || !s || !v || n<3 || n>64)return 0;
    const uint8_t *ctx=(const uint8_t *)c40_ptr(s);
    const uint8_t *sw=ctx?(const uint8_t *)c40_ptr(ctx+16):NULL;
    if(!sw)return 0;
    unsigned mask=c24_word(s+0x124),fmt=c24_word(s+16),mode=sw[16];
    unsigned short kind;memcpy(&kind,sw+0x90,2);
    unsigned cls=mask!=1?0:fmt==~0u?1:kind==3?2:3;
    ZB_ADD(c53_seen[cls]);
    if(fmt==1)ZB_ADD(c53_fmt1);
    if(fmt==~0u)ZB_ADD(c53_unknown);
    if(c24_word(s+32)==1 && c24_word(s+36)==1 && fmt==~0u)ZB_ADD(c53_solid);
    if(mask!=1)return c55_open(ctx,fmt,mask,mode,kind);
    if(n!=4)return 0;
    float l=4097,t=4097,r=-4097,b=-4097;int clip[4];
    memcpy(clip,s+0x110,16);
    for(unsigned i=0;i<4;i++){
        float x=v[i].x,y=v[i].y;
        if(!(x>=-4096 && x<=4096 && y>=-4096 && y<=4096 && v[i].w==1))return 0;

        if(x<l)l=x;if(x>r)r=x;if(y<t)t=y;if(y>b)b=y;
    }
    unsigned corners=0;
    for(unsigned i=0;i<4;i++){
        if((v[i].x!=l && v[i].x!=r)||(v[i].y!=t && v[i].y!=b))return 0;
        corners|=1u<<((v[i].x==r)+2*(v[i].y==b));
    }
    if(corners!=15 || clip[0]<0 || clip[1]<0 || clip[2]>828 || clip[3]>1792)return 0;
    if(l<clip[0])l=clip[0];if(t<clip[1])t=clip[1];
    if(r>clip[2])r=clip[2];if(b>clip[3])b=clip[3];
    if(l>=r || t>=b)return 0;
    /* Only retain whole pixels inside the clipped quad. */
    l=(int)l+(l>(int)l);t=(int)t+(t>(int)t);r=(int)r;b=(int)b;
    if(l>=r || t>=b || (r-l)*(b-t)<1024)return 0;
    unsigned w=r-l,h=b-t,large=w*h>C53_SMALL;
    ZB_ADD(c53_geometry);
    if(!zb_lock(&c53.gate)){ZB_ADD(c53_busy);return 0;}
    unsigned slot=large?C53_SLOTS:((w*31+h*13+mask+fmt+mode*5)&(C53_SLOTS-1));
    struct c53_entry *e=c53_cache+slot;
    if(!e->pixels)e->pixels=calloc(large?828*1792:C53_SMALL,4);
    if(!e->pixels){ZB_SET(c53.gate,0);return 0;}
    c53.ready=e->valid && e->w==w && e->h==h && e->fmt==fmt && e->mask==mask &&
        e->mode==mode && e->kind==kind && c23_time()-e->stamp<=250000;
    if(c53.ready)ZB_ADD(c53_repeat);
    e->w=w;e->h=h;e->fmt=fmt;e->mask=mask;e->mode=mode;e->kind=kind;e->valid=0;
    c53.e=e;c53.ctx=ctx;c53.l=l;c53.t=t;
    memset(c53.count,0,h*sizeof(unsigned));memset(c53.mixed,0,h*sizeof(unsigned));
    memset(c53.bits,0,h*sizeof(c53.bits[0]));
    ZB_SET(c53.token,c40_token);
    return 1;
}
static int c53_submit(void){
    struct c53_entry *e=c53.e;
    if(!c53.ready || ZB_GET(c41_jobs)>=2 || ZB_GET(c41_elapsed)>8000 ||
       c23_time()<ZB_GET(c24_touch_until))return 0;
    ZB_ADD(c41_try);ZB_ADD(c41_geom);
    unsigned w=e->w,h=e->h;
    int ok=c53_issue(c53.ctx,(uintptr_t)e->pixels,w*4,w,h,c53.l,c53.t,c53.l,c53.t,
                     w,h,(w+15)&~15u,0,0,c40_token);
    if(ok && e==&c55_plane)c55_jobs++;
    if(ok)ZB_ADD(c53_sent);
    return ok;
}
static void c53_note(uint32_t *d,const uint32_t *bg,const uint32_t *fg,unsigned long n){
    if(!c40_token || c40_token!=ZB_GET(c53.token) || c50_current.desktop!=c40_token ||
       !n || n>828 || !fg || !d || !bg)return;
    struct c53_entry *e=c53.e;
    unsigned cls=e->mask!=1?0:e->fmt==~0u?1:e->kind==3?2:3;
    ZB_ADD(c53_calls[cls]);
    uintptr_t off=(uintptr_t)d-c50_current.base;
    if(d!=bg || off>=3328*1792 || (off&3)){ZB_ADD(c53_off);return;}
    unsigned x=off%3328/4,y=off/3328,stride=e->w;
    if(x+n>828){ZB_ADD(c53_off);return;}
    if(e!=&c55_plane){
        y-=c53.t;
        if(y>=e->h || x+n<=c53.l || x>=c53.l+e->w){ZB_ADD(c53_off);return;}
        if(x<c53.l){unsigned skip=c53.l-x;fg+=skip;bg+=skip;n-=skip;x=c53.l;}
        x-=c53.l;if(x+n>e->w)n=e->w-x;
    }
    if(!zb_lock(c53.row+y)){ZB_ADD(c53_busy);return;}
    if(e==&c55_plane){
        stride=828;
        if(!c53.count[y]){
            memset(c53.bits[y],0,sizeof(c53.bits[y]));c53.mixed[y]=0;
            c55_left[y]=x;c55_right[y]=x+n;
        }
        if(x<c55_left[y])c55_left[y]=x;
        if(x+n>c55_right[y])c55_right[y]=x+n;
    }
    memcpy(e->pixels+y*stride+x,fg,n*4);
    if(!c53.mixed[y])c53.mixed[y]=c23_overlap(fg,bg,n);
    while(n){
        unsigned shift=x&63,k=n<64-shift?n:64-shift;
        uint64_t m=(~(uint64_t)0>>(64-k))<<shift,*bits=&c53.bits[y][x>>6];
        c53.count[y]+=__builtin_popcountll(m&~*bits);*bits|=m;
        x+=k;n-=k;
    }
    ZB_SET(c53.row[y],0);
}
static void c53_close(void){
    ZB_SET(c53.token,0);
    struct c53_entry *e=c53.e;
    if(e==&c55_plane){
        c55_close();c53.ctx=NULL;c53.e=NULL;ZB_SET(c53.gate,0);return;
    }
    unsigned y=0,mixed=0;
    for(;y<e->h && c53.count[y]==e->w;y++)mixed|=c53.mixed[y];
    if(y!=e->h)ZB_ADD(c53_miss);
    else if(!mixed)ZB_ADD(c53_reject);
    else{
        e->stamp=c23_time();e->valid=1;ZB_ADD(c53_saved);
        if(e->fmt==~0u && !memcmp(e->pixels,e->pixels+1,(e->w*e->h-1)*4))ZB_ADD(c53_uniform);
    }
    c53.ctx=NULL;c53.e=NULL;ZB_SET(c53.gate,0);
}
static void c53_dump(void){
    say("manet-z55: opened=%u empty=%u sparse=%u small=%u clear=%u kept=%u rows=%u seen=%u area=%u peak=%u jobs=%u used=%u\n",
        c55_opened,c55_empty,c55_sparse,c55_small,c55_clear,c55_kept,c55_rows,c55_seen,c55_area,c55_peak,c55_jobs,c55_adopt);
    say("manet-z53: multi=%u special=%u surface=%u other=%u fmt1=%u unknown=%u singleton=%u rect=%u missing=%u opaqueOrEmpty=%u saved=%u uniform=%u repeat=%u sent=%u used=%u busy=%u\n",
        c53_seen[0],c53_seen[1],c53_seen[2],c53_seen[3],c53_fmt1,c53_unknown,c53_solid,c53_geometry,c53_miss,c53_reject,c53_saved,c53_uniform,c53_repeat,c53_sent,c53_applied,c53_busy);
    say("manet-z53: multiCalls=%u specialCalls=%u surfaceCalls=%u otherCalls=%u outside=%u\n",
        c53_calls[0],c53_calls[1],c53_calls[2],c53_calls[3],c53_off);
}
