/* Post-filter Sover only. The renderer still performs clipping, texture
 * sampling and mask evaluation. c50_polygon joins its workers before we
 * return a single byte to CA. Offsets below refer only to that call. */
enum { C76_W=816,C76_H=2048,C76_MIN=8192 };
struct c76_stats {
    unsigned poly,temp,scaled,large,armed,range,alias,conflict,raw,trim,clear,solid;
    unsigned jobs,ok,area,used,mixed,zoom,intermediate,cpu,stale,us,peak;
};
static struct c76_stats c76_phase[5];
struct c76_run { unsigned pos; unsigned short x,n,mix; };
struct c76_row { unsigned lock,owner,num; struct c76_run runs[12]; };
static struct c76_row c76_rows[C76_H];
static unsigned c76_owner,c76_count,c76_lo,c76_hi;
static uint64_t c76_next;
static unsigned c77_held[5],c77_scaled[5],c77_ready[5],c77_used[5];
/* A request becomes eligible at 17 ms + i*43 ms. The first 30 ms
 * of each release are reserved for scale candidates. No queue or sleeps. */
static unsigned c77_slot(unsigned jobs,uint64_t dt){
    unsigned release=17000+jobs*43000;
    if(jobs>=16 || dt<release)return 0;
    return dt-release<30000?1:2;
}
typedef unsigned c77_v __attribute__((vector_size(16)));
/* Fast exact opacity test. Unaligned loads remain bounded on every row. */
static int c77_opaque(const uint32_t *f,unsigned n){
    if((f[0]&f[n-1]&f[n/2])<0xff000000u)return 0;
    c77_v a={~0u,~0u,~0u,~0u};
    while(n>=4){c77_v b;memcpy(&b,f,16);a&=b;f+=4;n-=4;}
    if((a[0]&a[1]&a[2]&a[3])<0xff000000u)return 0;
    while(n)if(f[--n]<0xff000000u)return 0;
    return 1;
}
static const uint32_t c77_blank[828]={0};
#define C76_ADD(a,b) __atomic_fetch_add(&(a),(unsigned)(b),__ATOMIC_RELAXED)
static int c76_geometry(const struct c40_vertex *v,unsigned n,const uint8_t *state,unsigned *scaled){
    if(!v || n<3 || n>64 || !state)return 0;
    const uint8_t *ctx=(const uint8_t *)c40_ptr(state);
    const uint8_t *sw=ctx?(const uint8_t *)c40_ptr(ctx+16):0;
    int texture=sw && (c24_word(state+0x124)&1);
    float a[4]={0},lo[4]={0},hi[4]={0};
    if(texture)memcpy(a,sw+0x60,16);
    for(unsigned i=0;i<n;i++){
        if(v[i].w!=1)return 0;
        float z[4]={v[i].x,v[i].y,0,0};
        if(texture)for(unsigned k=0;k<2;k++)z[k+2]=__builtin_fmaf(v[i].uv[k],a[k],a[k+2]);
        for(unsigned k=0;k<4;k++){
            if(!(z[k]>=-16384 && z[k]<=16384))return 0;
            if(!i || z[k]<lo[k])lo[k]=z[k];
            if(!i || z[k]>hi[k])hi[k]=z[k];
        }
    }
    float dx=hi[0]-lo[0],dy=hi[1]-lo[1];
    if(texture && n==4 && dx>0 && dy>0){
        unsigned w=c24_word(state+32),h=c24_word(state+36);
        float u=(hi[2]-lo[2])*w,t=(hi[3]-lo[3])*h;
        *scaled=w && h && w<=16384 && h<=16384 && u>0 && t>0 &&
                (__builtin_fabsf(u-dx)>1 || __builtin_fabsf(t-dy)>1);
    }
    return dx*dy>=(*scaled?2048:C76_MIN);
}
static int c76_open(struct c50_tag *t,const struct c40_vertex *v,unsigned n,const uint8_t *state){
    unsigned p=ZB_GET(c76_held);
    if(p<2 || p>4 || !t->polygon || !c23_window())return 0;
    struct c76_stats *s=c76_phase+p;
    t->phase76=p;ZB_ADD(s->poly);if(!t->desktop)ZB_ADD(s->temp);
    int large=c76_geometry(v,n,state,&t->scale76);
    if(t->scale76)ZB_ADD(s->scaled);
    if(!large || !t->image || !t->pitch || t->height>C76_H ||
       t->width*t->height<(t->scale76?2048:C76_MIN) || t->image+t->pitch*t->height<t->image)return 0;
    ZB_ADD(s->large);
    if(t->scale76)ZB_ADD(c77_scaled[p]);
    if(ZB_GET(c41_on) || ZB_GET(s->jobs)>=16 || !zb_lock(&c23_gate))return 0;
    uint64_t now=c23_time();
    uint64_t at=ZB_GET(c56_base[p-1]);
    unsigned slot=c77_slot(ZB_GET(s->jobs),now>=at?now-at:0);
    if(!slot || (slot==1 && !t->scale76) || now<c76_next || now<ZB_GET(c24_touch_until) || !c23_collect() || !c72_allowed(0) ||
       p!=ZB_GET(c76_held) || ZB_GET(s->jobs)>=16){
        ZB_SET(c23_gate,0);return 0;
    }
    if(t->scale76)ZB_ADD(c77_ready[p]);
    c76_lo=t->height;c76_hi=c76_count=0;
    ZB_ADD(s->armed);ZB_SET(c76_owner,t->polygon);
    return 1;
}
static void c76_flush(struct c50_tag t,struct c76_row *row,unsigned y,int ok){
    struct c76_stats *s=c76_phase+t.phase76;
    for(unsigned j=0;j<row->num;j++){
        struct c76_run r=row->runs[j];
        uint32_t *d=(uint32_t *)(t.image+y*t.pitch)+r.x;
        if(memcmp(d,c23_base+r.pos,4*r.n)){ZB_ADD(s->stale);continue;}
        if(!ok){
            zf_over((const void *)(c23_src+r.pos),(const void *)(c23_base+r.pos),(void *)d,r.n);
            C76_ADD(s->cpu,r.n);continue;
        }
        memcpy(d,c23_dst+r.pos,4*r.n);
        s->used+=r.n;s->mixed+=r.mix;
        if(t.scale76)s->zoom+=r.n;
        if(!t.desktop)s->intermediate+=r.n;
    }
    row->num=0;
}
static int c76_span(uint32_t *dst,const uint32_t *bg,const uint32_t *fg,unsigned long n){
    struct c50_tag t=c50_current;
    if(!t.phase76 || !n || n>828 || !fg || !dst || dst!=bg || (((uintptr_t)dst|(uintptr_t)fg)&3))return 0;
    struct c76_stats *s=c76_phase+t.phase76;
    uintptr_t off=(uintptr_t)dst-t.image,src=(uintptr_t)fg,end=t.image+t.pitch*t.height;
    if(!t.image || !t.pitch || off>=t.pitch*t.height || off%t.pitch+4*n>4*t.width){
        ZB_ADD(s->range);return 0;
    }
    if(src+4*n<src || (src<end && src+4*n>t.image)){ZB_ADD(s->alias);return 0;}
    C76_ADD(s->raw,n);
    unsigned x=off%t.pitch/4,y=off/t.pitch;
    int live=t.polygon && t.polygon==ZB_GET(c76_owner);
    struct c76_row *row=NULL;
    if(live){
        row=c76_rows+y;
        if(!zb_lock(&row->lock)){ZB_ADD(s->conflict);return 0;}
        if(row->owner!=t.polygon){row->owner=t.polygon;row->num=0;}
        for(unsigned i=0;i<row->num;i++){
            struct c76_run r=row->runs[i];
            if(x<r.x+r.n && x+n>r.x){
                ZB_ADD(s->conflict);c76_flush(t,row,y,0);break;
            }
        }
    }
    int done=0;
    unsigned l=0,h=n;
    if(!fg[0] && !fg[h-1] && !fg[h/2] && !memcmp(c77_blank,fg,4*n)){
        C76_ADD(s->trim,n);done=1;goto out;
    }
    while(l<h && !fg[l])l++;
    while(h>l && !fg[h-1])h--;
    if(l==h){C76_ADD(s->trim,n);done=1;goto out;}
    if(h-l>=32){
        unsigned b=bg[l] || bg[h-1] || bg[(l+h)/2] || memcmp(c77_blank,bg+l,4*(h-l));
        if(!b || c77_opaque(fg+l,h-l)){
            memcpy(dst+l,fg+l,4*(h-l));
            if(!b)C76_ADD(s->clear,h-l);else C76_ADD(s->solid,h-l);
            done=1;goto trim;
        }
    }
    if(!live || row->num==12 || h-l<16)goto out;
    unsigned mixed=c23_overlap(fg+l,bg+l,h-l);
    if(!mixed)goto out;
    unsigned pos=ZB_GET(c76_count);
    do{
        if(pos+h-l>C76_W*CA23_HEIGHT)goto out;
    }while(!__atomic_compare_exchange_n(&c76_count,&pos,pos+h-l,0,__ATOMIC_RELAXED,__ATOMIC_RELAXED));
    unsigned low=ZB_GET(c76_lo),high=ZB_GET(c76_hi);
    while(y<low && !__atomic_compare_exchange_n(&c76_lo,&low,y,0,__ATOMIC_RELAXED,__ATOMIC_RELAXED)){}
    while(y>=high && !__atomic_compare_exchange_n(&c76_hi,&high,y+1,0,__ATOMIC_RELAXED,__ATOMIC_RELAXED)){}
    memcpy(c23_src+pos,fg+l,4*(h-l));memcpy(c23_base+pos,bg+l,4*(h-l));
    row->runs[row->num++]=(struct c76_run){pos,x+l,h-l,mixed};
    done=1;
trim:
    C76_ADD(s->trim,n-(h-l));
out:
    if(row)ZB_SET(row->lock,0);
    return done;
}
static void c76_finish(struct c50_tag t){
    ZB_SET(c76_owner,0);
    struct c76_stats *s=c76_phase+t.phase76;
    unsigned len=c76_count,h=(len+C76_W-1)/C76_W;
    int ok=0;
    if(len){c74_saved=0;c23_count=0;}
    if(t.scale76)C76_ADD(c77_held[t.phase76],len);
    if(len>=(t.scale76?2048:C76_MIN) && t.phase76==ZB_GET(c76_held) && c23_begin(t.phase76==4,C76_W,h)){
        memset(c23_src+len,0,4*(h*C76_W-len));memset(c23_base+len,0,4*(h*C76_W-len));
        ZB_ADD(s->jobs);s->area+=h*C76_W;
        c23_issue(NULL);ok=c23_accept();
        if(ok){s->ok++;if(t.scale76)c77_used[t.phase76]++;}
        s->us+=c23_elapsed;if(s->peak<c23_elapsed)s->peak=c23_elapsed;
        c76_next=c23_time()+16667;
    }
    for(unsigned y=c76_lo;y<c76_hi;y++){
        struct c76_row *row=c76_rows+y;
        if(row->owner==t.polygon)c76_flush(t,row,y,ok);
    }
    ZB_SET(c23_gate,0);
}
static void c76_dump(void){
    for(unsigned p=2;p<=4;p++){
        struct c76_stats *s=c76_phase+p;
        say("manet-z77: p=%u scaled_large=%u armed=%u staged=%u submitted=%u\n",p*2,
            c77_scaled[p],c77_ready[p],c77_held[p],c77_used[p]);
        say("manet-z76: p=%u poly=%u temp=%u scaled=%u large=%u armed=%u raw=%u trim=%u clear=%u solid=%u range=%u alias=%u conflict=%u\n",
            p*2,s->poly,s->temp,s->scaled,s->large,s->armed,s->raw,s->trim,s->clear,s->solid,s->range,s->alias,s->conflict);
        say("manet-z76g: p=%u jobs=%u ok=%u area=%u used=%u mixed=%u zoom=%u intermediate=%u cpu=%u stale=%u us=%u peak=%u\n",
            p*2,s->jobs,s->ok,s->area,s->used,s->mixed,s->zoom,s->intermediate,s->cpu,s->stale,s->us,s->peak);
    }
    say("manet-z76h: skipped=%u\n",c76_skipped);
}
