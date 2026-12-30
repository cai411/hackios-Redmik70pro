/* Trial a complete 1:1 desktop surface while RenderState owns its inputs.
 * The CA23 gate protects the snapshots until the synchronous polygon returns.
 * Do not infer the compositing operator from geometry. Only Sover callers
 * with matching live pixels may consume the result. */
static unsigned c41_try,c41_geom,c41_valid,c41_busy,c41_jobs,c41_ok,c41_mixed,c41_equal;
static unsigned c41_gate,c41_on,c41_hits,c41_pixels,c41_diff,c41_changed,c41_elapsed,c41_skip;
static unsigned c41_sid,c41_serial,c41_count,c41_whole;
static uintptr_t c41_base,c44_source,c44_stride;
static unsigned c44_seen[5],c44_direct,c44_identity,c44_used,c44_pixels,c44_blends;
static uint64_t c41_map[(828*1792+63)/64];
static int c41_check(uintptr_t addr,int again){
    struct ca31_req q={.ptr={0,addr,0},.n=828};
    if(ioctl(zd_fd,_IOWR('H',52,struct ca31_req),&q))return 0;
    struct ca31_view *d=q.view+1;
    if(!c31_valid(d) || d->writers!=1 || !d->serial || d->x || d->y ||
       d->w!=828 || d->h!=1792 || d->pitch!=3328)return 0;
    if(again)return c41_sid==d->sid && c41_serial==d->serial;
    c41_sid=d->sid;c41_serial=d->serial;return 1;
}
static unsigned c42_bad[16],c42_pitch,c42_row,c42_size,c42_flags,c42_external;
static int c42_drop(unsigned i){ZB_ADD(c42_bad[i]);return 0;}
static unsigned c42_live(uintptr_t src,uintptr_t pitch,unsigned *sid){
    struct ca31_req q={.ptr={src,0,0},.n=828};
    if(ioctl(zd_fd,_IOWR('H',52,struct ca31_req),&q))return 0;
    struct ca31_view *v=q.view;
    if(!c31_valid(v)||v->writers||v->x||v->y||v->w!=828||v->h!=1792||v->pitch!=pitch)return 0;
    *sid=v->sid;return v->serial;
}
/* Map a translated 1:1 quad to its visible destination and packed GPU origin.
   Only compare live Sover operands for cropped jobs. No sampler substitution. */
static unsigned c52_x,c52_y,c52_w,c52_h,c52_pitch,c52_partial,c52_area,c52_complete;
static unsigned c52_reject[8],c52_rect,c52_solid,c52_full,c52_nonquad;
static int c52_drop(unsigned k){ZB_ADD(c52_reject[k]);return 0;}
static unsigned c53_job,c53_applied;
static int c53_issue(const uint8_t *ctx,uintptr_t src,uintptr_t pitch,unsigned w,unsigned h,
                     int x,int y0,int l,int top,unsigned rw,unsigned rh,unsigned rp,
                     unsigned sid,unsigned serial,unsigned token){
    ZB_ADD(c41_valid);
    if(!zb_lock(&c23_gate)){ZB_ADD(c41_busy);return 0;}
    unsigned group=ZB_GET(zc_group);
    unsigned reason=8;
    if(!group || group>2)goto skip;
    reason=9;if(!c23_window())goto skip;
    reason=10;if(!c23_collect())goto skip;
    reason=11;if(c23_time()<ZB_GET(c24_touch_until) ||
       c41_jobs>=2 || c41_elapsed>8000)goto skip;
    reason=12;
    uintptr_t dst=c40_ptr(ctx+0xa38);
    if(!dst || !c41_check(dst,0)){
        dst=c40_ptr(ctx+0xa40);
        if(!dst || !c41_check(dst,0))goto skip;
    }
    zb_buf a={(void *)src,h,w,pitch},b={(void *)dst,1792,828,3328};
    reason=13;
    if((sid && sid==c41_sid) || src==dst || !c23_image_valid(&a,w,h) || !c23_image_valid(&b,828,1792) ||
       c23_alias(&a,&b))goto skip;
    reason=14;if(!c23_begin(group-1,rw,rh))goto skip;
    uint64_t start=c23_time();
    unsigned mixed=0;c23_count=0;
    for(unsigned y=0;y<rh;y++){
        unsigned o=y*rp;
        memcpy(c23_src+o,(const void *)(src+(y+top-y0)*pitch+4*(l-x)),4*rw);
        memcpy(c23_base+o,(const void *)(dst+(y+top)*3328+4*l),4*rw);
        memset(c23_src+o+rw,0,4*(rp-rw));memset(c23_base+o+rw,0,4*(rp-rw));
        if(!mixed)mixed=c23_overlap(c23_src+o,c23_base+o,rw);
    }
    reason=15;
    unsigned check=0;
    if(serial && (c42_live(src,pitch,&check)!=serial || check!=sid))goto skip;
    if(mixed)ZB_ADD(c41_mixed);
    ZB_ADD(c41_jobs);c23_groups[group-1].sources+=2;c23_groups[group-1].pairs++;
    c23_issue(NULL);
    if(!c23_accept())goto skip;
    ZB_ADD(c41_ok);c52_area+=rw*rh;
    ZB_SET(c41_elapsed,(unsigned)(c23_time()-start));
    if(!c41_check(dst,1))goto skip;
    c53_job=token;
    c52_x=l;c52_y=top;c52_w=rw;c52_h=rh;c52_pitch=rp;
    c52_partial=rw!=828 || rh!=1792;
    if(c52_partial)ZB_ADD(c52_rect);
    c44_source=src;c44_stride=pitch;c41_base=dst;c41_count=0;memset(c41_map,0,sizeof(c41_map));
    ZB_SET(c41_on,1);
    return 1;
skip:
    c42_drop(reason);ZB_ADD(c41_skip);ZB_SET(c23_gate,0);return 0;
}
#include "manet-z53-operand.inc"
static int c41_begin(const uint8_t *state,const struct c40_vertex *v,unsigned n){
    if(!v || !state || n!=4){ZB_ADD(c52_nonquad);return 0;}
    unsigned w=c24_word(state+32),h=c24_word(state+36);
    if(w==1 && h==1)ZB_ADD(c52_solid);
    if(w==828 && h==1792)ZB_ADD(c52_full);
    if(ZB_GET(c41_jobs)>=2 || ZB_GET(c41_elapsed)>8000)return 0;
    ZB_ADD(c41_try);
    if(c24_word(state+0x124)!=1)return c52_drop(0);
    if(c24_word(state+16)!=1)return c52_drop(1);
    if(!w || !h || w>828 || h>1792)return c52_drop(2);
    const uint8_t *ctx=(const uint8_t *)c40_ptr(state);
    const uint8_t *sw=ctx?(const uint8_t *)c40_ptr(ctx+16):NULL;
    unsigned short kind=0;
    if(!sw)return c52_drop(3);
    memcpy(&kind,sw+0x90,2);
    if(kind!=3)return c52_drop(3);
    if(!(v[0].x>=-828 && v[0].x<828 && v[0].y>=-1792 && v[0].y<1792))return c52_drop(4);
    int x=(int)v[0].x,y0=(int)v[0].y;
    unsigned corners=0;
    for(unsigned i=0;i<4;i++){
        int u=v[i].x>x,t=v[i].y>y0;
        if(v[i].x!=x+(int)w*u || v[i].y!=y0+(int)h*t || v[i].w!=1)return c52_drop(4);
        corners|=1u<<(u+2*t);
        if(__builtin_fmaf(v[i].uv[0],c40_float(sw+0x60),c40_float(sw+0x68))!=u ||
           __builtin_fmaf(v[i].uv[1],c40_float(sw+0x64),c40_float(sw+0x6c))!=t)return c52_drop(5);
    }
    if(corners!=15)return c52_drop(4);
    int clip[4];memcpy(clip,state+0x110,16);
    if(clip[0]<0 || clip[1]<0 || clip[2]>828 || clip[3]>1792)return c52_drop(6);
    int l=x>clip[0]?x:clip[0],top=y0>clip[1]?y0:clip[1];
    int r=x+(int)w,bottom=y0+(int)h;
    if(r>clip[2])r=clip[2];
    if(bottom>clip[3])bottom=clip[3];
    if(l>=r || top>=bottom)return c52_drop(6);
    unsigned rw=r-l,rh=bottom-top,rp=(rw+15)&~15u;
    if(rw*rh<1024)return c52_drop(7);
    ZB_ADD(c41_geom);
    const uint8_t *surface=(const uint8_t *)c40_ptr(sw+0xb0);
    uintptr_t src=c40_ptr(state+8),pitch=c40_ptr(state+24);
    if(!surface)return c42_drop(0);
    uintptr_t row=c40_ptr(surface+0xa0),size=c40_ptr(surface+0xb8);
    unsigned flags=c24_word(surface+0x64),sid=0,serial=0;
    ZB_SET(c42_pitch,(unsigned)pitch);ZB_SET(c42_row,(unsigned)row);
    ZB_SET(c42_size,(unsigned)size);ZB_SET(c42_flags,flags);
    if(!src || (src&3))return c42_drop(1);
    if(pitch<4*w || pitch>65536 || (pitch&3))return c42_drop(2);
    if(c40_ptr(surface+0xa8)!=src)return c42_drop(3);
    if(row!=pitch)return c42_drop(4);
    if(c24_word(surface+0x40)!=w || c24_word(surface+0x44)!=h)return c42_drop(5);
    /* 24B119 45b72fc..45b7308: CSINC selects 9 on EQ, 1 otherwise.
       Only accept the observed four-byte variant, never A8 (8). */
    if((flags&15)!=15)return c42_drop(6);
    if(size<pitch*(h-1)+4*w){
        if(w!=828 || h!=1792)return c42_drop(7);
        serial=c42_live(src,pitch,&sid);
        if(!serial)return c42_drop(7);
        ZB_ADD(c42_external);
    }
    return c53_issue(ctx,src,pitch,w,h,x,y0,l,top,rw,rh,rp,sid,serial,0);
}
static void c44_mark(uintptr_t off,unsigned n){
    unsigned pos=off/3328*828+off%3328/4;
    while(n){
        unsigned bit=pos&63,k=n<64-bit?n:64-bit;
        uint64_t m=(~(uint64_t)0>>(64-k))<<bit;
        c41_count+=__builtin_popcountll(m&~c41_map[pos>>6]);c41_map[pos>>6]|=m;
        pos+=k;n-=k;
    }
}

/* The copy sampler may bypass Sover entirely. Only replace exact point or
 * bilinear texel centres where the GPU result is also the current texel. */
static int c44_copy(unsigned k,const uint8_t *sd,unsigned n,uint32_t *d){
    if(k>4 || !sd || !d || !n || n>828 || !zb_lock(&c41_gate))return 0;
    int used=0;
    if(!ZB_GET(c41_on) || c52_partial)goto end;
    ZB_ADD(c44_seen[k]);
    uintptr_t off=(uintptr_t)d-c41_base;
    if(off>=3328*1792 || (off&3) || off%3328+n*4>3312)goto end;
    ZB_ADD(c44_direct);
    if(k!=1 && k!=2)goto end;
    unsigned x=off%3328/4,y=off/3328;
    const uint8_t *info=(const uint8_t *)c40_ptr(sd);
    if(!info || c40_ptr(info)!=c44_source || c40_ptr(info+16)!=c44_stride ||
       c24_word(info+24)!=828 || c24_word(info+28)!=1792 ||
       c24_word(info+32)!=(828u<<16)-1 || c24_word(info+36)!=(1792u<<16)-1 ||
       c24_word(sd+52)!=x*65536+32768 || c24_word(sd+56)!=65536 ||
       c24_word(sd+60)!=y*65536+32768 || c24_word(sd+64))goto end;
    ZB_ADD(c44_identity);
    uint32_t *result=c23_dst+off/4;
    if(memcmp(result,(const void *)(c44_source+y*c44_stride+x*4),4*n))goto end;
    memcpy(d,result,n*4);c44_mark(off,n);used=1;
    ZB_ADD(c44_used);__atomic_fetch_add(&c44_pixels,n,__ATOMIC_RELAXED);
    __atomic_fetch_add(&c41_pixels,n,__ATOMIC_RELAXED);
end:
    ZB_SET(c41_gate,0);return used;
}
static int c41_consume(uint32_t *dst,const uint32_t *bg,const uint32_t *fg,unsigned long n){
    ZB_ADD(c44_blends);
    if(!ZB_GET(c41_on) || !n || n>828 || !dst || dst!=bg || !fg || fg==dst ||
       zb_partial(fg,dst,4*n) || !zb_lock(&c41_gate))return 0;
    int hit=0;
    if(!ZB_GET(c41_on))goto end;
    uintptr_t off=(uintptr_t)dst-c41_base;
    if(off>=1792*3328 || off%4 || off%3328+4*n>3312)goto end;
    if(c53_job && (c40_token!=c53_job || c50_current.desktop!=c53_job))goto end;
    unsigned x=off%3328/4,y=off/3328;
    if(x<c52_x || y<c52_y || x+n>c52_x+c52_w || y>=c52_y+c52_h)goto end;
    unsigned i=(y-c52_y)*c52_pitch+x-c52_x;
    if(memcmp(c23_src+i,fg,4*n) || memcmp(c23_base+i,bg,4*n)){ZB_ADD(c41_diff);goto end;}
    memcpy(dst,c23_dst+i,4*n);
    if(c53_job)c53_applied+=n;
    ZB_ADD(c41_hits);__atomic_fetch_add(&c41_pixels,(unsigned)n,__ATOMIC_RELAXED);
    c44_mark(off,n);
    hit=1;
end:
    ZB_SET(c41_gate,0);return hit;
}
static void c41_finish(void){
    ZB_SET(c41_on,0);
    while(!zb_lock(&c41_gate)){}
    c53_job=0;
    if(c41_count==c52_w*c52_h)ZB_ADD(c52_complete);
    if(c41_count==828*1792)ZB_ADD(c41_whole);
    if(c41_check(c41_base,1)){
        unsigned y=0;
        for(;y<c52_h;y++)if(memcmp((const void *)(c41_base+3328*(y+c52_y)+4*c52_x),c23_dst+c52_pitch*y,4*c52_w))break;
        if(y==c52_h)ZB_ADD(c41_equal);
    }else ZB_ADD(c41_changed);
    ZB_SET(c41_gate,0);ZB_SET(c23_gate,0);
}
#include "manet-z46-nearest.inc"
static void c41_dump(void){
    c53_dump();
    say("manet-z52: area=%u partial=%u complete=%u solid=%u full=%u nonquad=%u mask=%u format=%u size=%u kind=%u xy=%u uv=%u clip=%u small=%u\n",
        c52_area,c52_rect,c52_complete,c52_solid,c52_full,c52_nonquad,c52_reject[0],c52_reject[1],c52_reject[2],c52_reject[3],c52_reject[4],c52_reject[5],c52_reject[6],c52_reject[7]);
    say("manet-z46: tables=%u mode=%u blend=%u calls=%u direct=%u same=%u pixels=%u n0=%u n1=%u n2=%u n3=%u\n",
        c46_tables,c46_mode,c46_blend,c46_calls,c46_direct,c46_same,c46_pixels,c46_modes[0],c46_modes[1],c46_modes[2],c46_modes[3]);
    say("manet-z44: s0=%u s1=%u s2=%u s3=%u s4=%u direct=%u identity=%u copied=%u pixels=%u blends=%u\n",
        c44_seen[0],c44_seen[1],c44_seen[2],c44_seen[3],c44_seen[4],c44_direct,c44_identity,c44_used,c44_pixels,c44_blends);
    say("manet-z42: surface=%u source=%u stride=%u address=%u rowMismatch=%u dimensions=%u format=%u capacity=%u group=%u window=%u pending=%u touch=%u target=%u alias=%u budget=%u result=%u pitch=%u row=%u size=%u flags=%u external=%u\n",
        ZB_GET(c42_bad[0]),ZB_GET(c42_bad[1]),ZB_GET(c42_bad[2]),ZB_GET(c42_bad[3]),ZB_GET(c42_bad[4]),ZB_GET(c42_bad[5]),ZB_GET(c42_bad[6]),ZB_GET(c42_bad[7]),ZB_GET(c42_bad[8]),ZB_GET(c42_bad[9]),ZB_GET(c42_bad[10]),ZB_GET(c42_bad[11]),ZB_GET(c42_bad[12]),ZB_GET(c42_bad[13]),ZB_GET(c42_bad[14]),ZB_GET(c42_bad[15]),
        ZB_GET(c42_pitch),ZB_GET(c42_row),ZB_GET(c42_size),ZB_GET(c42_flags),ZB_GET(c42_external));
    say("manet-z41: trials=%u geometry=%u valid=%u busy=%u skipped=%u jobs=%u ok=%u mixed=%u equal=%u changed=%u hits=%u pixels=%u diff=%u whole=%u elapsed=%u\n",
        ZB_GET(c41_try),ZB_GET(c41_geom),ZB_GET(c41_valid),ZB_GET(c41_busy),ZB_GET(c41_skip),ZB_GET(c41_jobs),ZB_GET(c41_ok),
        ZB_GET(c41_mixed),ZB_GET(c41_equal),ZB_GET(c41_changed),ZB_GET(c41_hits),ZB_GET(c41_pixels),ZB_GET(c41_diff),ZB_GET(c41_whole),ZB_GET(c41_elapsed));
}
