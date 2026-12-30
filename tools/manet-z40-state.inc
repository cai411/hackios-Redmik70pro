/* Local 24B119 SWContext observations. Never retain a readable image pointer.
 * Numeric tokens are compared only. The recorder never makes a rendering decision. */
struct c40_vertex {float x,y,z,w,uv[6];uint64_t tail;};
_Static_assert(sizeof(struct c40_vertex)==48,"vertex ABI");
struct c40_slot {uintptr_t ctx,image,texture;unsigned id;};
struct c40_draw {
    unsigned order,scope,task,mask,n,id[3],kind[3],w[3],h[3],fmt[3],perspective;
    int clip[4];
    float xy[4][3],uv[3][4][2];
};
static struct c40_slot c40_slots[256];
static struct c40_draw c40_records[128];
static unsigned c40_lock,c40_installed,c40_bound,c40_deleted,c40_final,c40_tasks,c40_poly,c40_traced;
static unsigned c40_desktop,c40_multi,c40_links,c40_drops,c40_perspective,c40_large,c40_ended;
static unsigned c40_full,c40_confirm,c40_overflow,c40_unbound,c40_vary,c40_sequence,c40_kept;
static unsigned c40_seen_sid,c40_seen_serial,c40_distinct,c40_last_source,c40_calls,c40_clipped;
static unsigned c40_active;
static _Thread_local unsigned c40_task,c40_token;
static _Thread_local uintptr_t c40_context;
static inline uintptr_t c40_ptr(const uint8_t *p){uintptr_t v;memcpy(&v,p,sizeof v);return v;}
static inline float c40_float(const uint8_t *p){float v;memcpy(&v,p,4);return v;}
static unsigned c40_hash(uintptr_t x){return (unsigned)((x>>4)^(x>>12))&255;}
static int c40_open(void){return ZB_GET(zc_group) && ZB_GET(zc_group)<=2 && c23_window();}
static void c40_bind(uintptr_t ctx,uintptr_t image,uintptr_t texture){
    if(!image || !ctx || !texture)return;
    if(!zb_lock(&c40_lock)){ZB_ADD(c40_drops);return;}
    struct c40_slot *s=c40_slots+c40_hash(image);
    if(s->image!=image || s->ctx!=ctx || s->texture!=texture){
        if(s->image && s->image!=image)ZB_ADD(c40_overflow);
        *s=(struct c40_slot){ctx,image,texture,++c40_sequence};
    }
    ZB_ADD(c40_bound);ZB_SET(c40_lock,0);
}
static void c40_release(uintptr_t image){
    if(!image)return;
    ZB_ADD(c40_deleted);
    if(!zb_lock(&c40_lock)){ZB_ADD(c40_drops);return;}
    struct c40_slot *s=c40_slots+c40_hash(image);
    if(s->image==image)*s=(struct c40_slot){0};
    ZB_SET(c40_lock,0);
}
static unsigned c40_capture(const struct c40_vertex *v,unsigned n,const uint8_t *state){
    if(!state || !v || n<3 || n>64 || !c40_open())return 0;
    const uint8_t *ctx=(const uint8_t *)c40_ptr(state);
    if(!ctx)return 0;
    const uint8_t *sw=(const uint8_t *)c40_ptr(ctx+16);
    if(!sw)return 0;
    unsigned mask=c24_word(state+0x124)&7;
    ZB_ADD(c40_poly);
    if(mask && (mask&(mask-1)))ZB_ADD(c40_multi);
    if(c40_task && c40_context==(uintptr_t)ctx)ZB_ADD(c40_traced);
    int bounds[4];memcpy(bounds,ctx+0xa60,16);
    if((int64_t)bounds[1]-bounds[0]!=828 || (int64_t)bounds[3]-bounds[2]!=1792)return 0;
    ZB_ADD(c40_desktop);
    if(!mask)return 0;
    struct ca31_req q={.ptr={0,c40_ptr(ctx+0xa38),c40_ptr(ctx+0xa40)},.n=1};
    if(!q.ptr[1] && !q.ptr[2])return 0;
    if(ZB_ADD(c40_calls)>=8192 || ioctl(zd_fd,_IOWR('H',52,struct ca31_req),&q))return 0;
    const struct ca31_view *d=q.view+1;
    if(!c31_valid(d))d++;
    if(!c31_valid(d) || d->writers!=1 || !d->serial || d->w!=828 || d->h!=1792 ||
       d->pitch!=3328 || d->x || d->y)return 0;
    ZB_ADD(c40_confirm);
    struct c40_draw item={.mask=mask,.n=n,.task=c40_context==(uintptr_t)ctx?c40_task:0};
    memcpy(item.clip,state+0x110,16);
    if(item.clip[0] || item.clip[1] || item.clip[2]!=828 || item.clip[3]!=1792)ZB_ADD(c40_clipped);
    unsigned count=n>4?4:n;
    for(unsigned j=0;j<count;j++){
        item.xy[j][0]=v[j].x;item.xy[j][1]=v[j].y;item.xy[j][2]=v[j].w;
        if(v[j].w!=1.f)item.perspective=1;
    }
    if(item.perspective)ZB_ADD(c40_perspective);
    if(!zb_lock(&c40_lock)){ZB_ADD(c40_drops);return 0;}
    if(c40_seen_sid!=d->sid || c40_seen_serial!=d->serial){
        c40_seen_sid=d->sid;c40_seen_serial=d->serial;c40_last_source=0;ZB_ADD(c40_ended);
    }
    item.scope=ZB_GET(c40_ended);
    item.order=ZB_ADD(c40_kept)+1;
    for(unsigned k=0;k<3;k++)if(mask&(1u<<k)){
        const uint8_t *desc=state+8+88*k,*a=sw+0x60+16*k;
        unsigned short kind;memcpy(&kind,sw+0x90+2*k,2);item.kind[k]=kind;
        uintptr_t image=c40_ptr(sw+0xb0+8*k);
        struct c40_slot *s=c40_slots+c40_hash(image);
        if(image && s->image==image && s->ctx==(uintptr_t)ctx && (kind==1 || kind==2)){
            item.id[k]=s->id;ZB_ADD(c40_links);
            if(c40_last_source && c40_last_source!=s->id)ZB_ADD(c40_distinct);
            c40_last_source=s->id;
        }else ZB_ADD(c40_unbound);
        item.w[k]=c24_word(desc+24);item.h[k]=c24_word(desc+28);item.fmt[k]=c24_word(desc+8);
        if(item.w[k]>=512 && item.h[k]>=512)ZB_ADD(c40_large);
        if(item.w[k]==828 && item.h[k]==1792)ZB_ADD(c40_full);
        float sx=c40_float(a),sy=c40_float(a+4),tx=c40_float(a+8),ty=c40_float(a+12);
        if(sx!=1 || sy!=1 || tx!=0 || ty!=0)ZB_ADD(c40_vary);
        for(unsigned j=0;j<count;j++){
            item.uv[k][j][0]=__builtin_fmaf(sx,v[j].uv[2*k],tx);
            item.uv[k][j][1]=__builtin_fmaf(sy,v[j].uv[2*k+1],ty);
        }
    }
    c40_records[(item.order-1)&127]=item;
    ZB_SET(c40_lock,0);
    return item.order;
}
static int c40_fixed(float x){return x>=-65536 && x<=65536?(int)(x*256):0;}
static void c40_dump(void){
    say("manet-z40: installed=%u bind=%u delete=%u final=%u tasks=%u poly=%u traced=%u multi=%u desktop=%u calls=%u confirm=%u kept=%u drops=%u collisions=%u\n",
        ZB_GET(c40_installed),ZB_GET(c40_bound),ZB_GET(c40_deleted),ZB_GET(c40_final),ZB_GET(c40_tasks),ZB_GET(c40_poly),ZB_GET(c40_traced),ZB_GET(c40_multi),
        ZB_GET(c40_desktop),ZB_GET(c40_calls),ZB_GET(c40_confirm),ZB_GET(c40_kept),ZB_GET(c40_drops),ZB_GET(c40_overflow));
    say("manet-z40: intervals=%u linked=%u unbound=%u changes=%u large=%u full=%u vary=%u perspective=%u clipped=%u live=%u\n",
        ZB_GET(c40_ended),ZB_GET(c40_links),ZB_GET(c40_unbound),ZB_GET(c40_distinct),ZB_GET(c40_large),ZB_GET(c40_full),ZB_GET(c40_vary),ZB_GET(c40_perspective),ZB_GET(c40_clipped),ZB_GET(c40_active));
    unsigned end=ZB_GET(c40_kept);
    for(unsigned i=end>16?end-16:0;i<end;i++){
        if(!zb_lock(&c40_lock))break;
        struct c40_draw r=c40_records[i&127];
        ZB_SET(c40_lock,0);
        if(r.order!=i+1)continue;
        for(unsigned k=0;k<3;k++)if(r.mask&(1u<<k)){
            say("manet-z40: draw=%u scope=%u task=%u n=%u slot=%u kind=%u id=%u fmt=%u w=%u h=%u clip=%d,%d,%d,%d xyuv256=%d,%d,%d,%d;%d,%d,%d,%d;%d,%d,%d,%d\n",
                r.order,r.scope,r.task,r.n,k,r.kind[k],r.id[k],r.fmt[k],r.w[k],r.h[k],
                r.clip[0],r.clip[1],r.clip[2],r.clip[3],
                c40_fixed(r.xy[0][0]),c40_fixed(r.xy[0][1]),c40_fixed(r.uv[k][0][0]),c40_fixed(r.uv[k][0][1]),
                c40_fixed(r.xy[1][0]),c40_fixed(r.xy[1][1]),c40_fixed(r.uv[k][1][0]),c40_fixed(r.uv[k][1][1]),
                c40_fixed(r.xy[2][0]),c40_fixed(r.xy[2][1]),c40_fixed(r.uv[k][2][0]),c40_fixed(r.uv[k][2][1]));
        }
    }
}
