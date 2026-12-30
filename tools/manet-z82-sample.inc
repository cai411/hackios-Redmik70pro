/* CA22 and CA23 share a hardware queue. Use dedicated storage for texture
 * and A8 samples. Work items own all inputs until the completion fence.
 * Verify a row byte for byte before reuse, including both live source taps. */
#include "manet-z22a-stripe.h"
typedef void (*c78_ref)(const uint8_t *,unsigned,uint32_t *,unsigned);
struct c78_stat {
    unsigned seen,eligible,locked,plan,submitted,done,area,failed,peak,checked,diff;
    unsigned stale,uses,px,filtered,partial,geometry,rows;
};
struct c78_lane {
    unsigned lock,phase,kind,ready,checks;
    uint64_t next;
    uint32_t *image,*result;
    uint8_t *alpha;
    struct za_strip strip;
    unsigned validated[ZA_ROWS];
};
/* Keep both strips until the gesture ends. One nonblocking lock per
 * format protects both entries, including the worker and every audit.
 * No source or result gets copied on a slot change. */
enum { C82_INPUT=524288, C82_SLOT=C82_INPUT+CA22_PITCH*ZA_ROWS };
_Static_assert(2*C82_SLOT<=CA22_PIXELS+CA22_PITCH*ZA_ROWS,"CA22 storage budget");
_Static_assert(2*C82_INPUT<=CA22_PIXELS,"A8 storage budget");
static struct c78_lane c78_lanes[4];
static unsigned c82_previous[2],c82_reuses[5][2],c82_px[5][2],c82_fixed[5][2];
/* Cheap speculative lookup only. The full view, row, byte comparison
 * and audit under the lane lock remain mandatory for every cache hit. */
struct c79_hint { unsigned stamp,seen; };
static _Thread_local struct c79_hint c79_hint[64];
static _Thread_local unsigned c79_tick[2];
static unsigned c79_key[2],c79_phase[2],c79_full[2];
static unsigned c79_patch[5][2],c79_short[5][2],c79_corrected[5][2];
static unsigned c79_fixed[4][ZA_ROWS];
static unsigned c79_repair(uint32_t *a,const uint32_t *b,unsigned n){
    unsigned indices[8],count=0;
    for(unsigned x=0;x<n;x++)if(a[x]!=b[x]){
        if(count==8 || count>=n/16)return 0;
        for(unsigned shift=0;shift<32;shift+=8){
            int diff=(int)((a[x]>>shift)&255)-(int)((b[x]>>shift)&255);
            if(diff>1 || diff< -1)return 0;
        }
        indices[count++]=x;
    }
    for(unsigned i=0;i<count;i++)a[indices[i]]=b[indices[i]];
    return count;
}
static struct c78_stat c78_stats[5][2];
static unsigned c78_fault,c78_fence;
static void c78_init(void){
    for(unsigned i=0;i<2;i++){
        struct c78_lane *l=c78_lanes+i;
        struct c78_lane *other=l+2;
        if(!l->image)l->image=calloc(2*C82_SLOT,sizeof(uint32_t));
        if(l->image){
            l->result=l->image+C82_INPUT;
            other->image=l->image+C82_SLOT;
            other->result=other->image+C82_INPUT;
        }
        if(i && !l->alpha)l->alpha=calloc(2*C82_INPUT,1);
        if(l->alpha)other->alpha=l->alpha+C82_INPUT;
    }
}
static int c78_view(struct z22_view *v,const uint8_t *sd,unsigned n,uint32_t *dst,unsigned k){
    if(!k)return sd[48]==5 && z22_view_row(v,sd,dst);
    const uint8_t *info=z22_ptr(sd);
    if(!info)return 0;
    struct z22_key *a=&v->key;
    unsigned bpp=k>=3?1:4;
    v->src=z22_ptr(info);
    memcpy(&v->stride,info+16,8);
    a->lx=z22_word(info+32);a->ly=z22_word(info+36);
    a->w=1+(a->lx>>16);a->h=1+(a->ly>>16);
    if(!v->src || a->w>4096 || a->h>4096 || a->w<2 || a->h<2 ||
        v->stride<a->w*bpp || v->stride>65536 ||
        z22_word(info+24)!=a->w || z22_word(info+28)!=a->h)return 0;
    uintptr_t src=(uintptr_t)v->src,d=(uintptr_t)dst;
    if(src+v->stride*a->h<src || d+4*n<d || (src<d+4*n && d<src+v->stride*a->h))return 0;
    a->x=(int)z22_word(sd+52);a->dx=(int)z22_word(sd+56);
    v->y=(int)z22_word(sd+60);
    if(a->dx<=0 || (int64_t)a->x+(int64_t)(n-1)*a->dx>2147483647)return 0;
    a->weight=a->maxx=0x3f800000;
    v->inv=1.f;
    v->qy=v->y<=32768?0:v->y>=((int)a->h-1)*65536+32768?(a->h-1)*256:(unsigned)(v->y-32768)>>8;
    return 1;
}
static void c78_mask_snapshot(struct c78_lane *l,const struct za_strip *p,const struct z22_view *v){
    for(unsigned j=0;j<p->io.height;j++){
        unsigned y=za_clipped(p->top+(int)j,v->key.h);
        uint8_t *a=l->alpha+p->io.pitch*j;
        memcpy(a+p->pad,v->src+y*v->stride+p->first,p->width);
        memset(a,a[p->pad],p->pad);
        unsigned end=p->pad+p->width;
        memset(a+end,a[end-1],p->io.pitch-end);
        uint32_t *b=l->image+p->io.pitch*j;
        for(unsigned x=0;x<p->io.pitch;x++)b[x]=a[x]*0x01010101u;
    }
}
static int c78_same(const struct c78_lane *l,const struct z22_view *v,unsigned row){
    const struct za_strip *p=&l->strip;
    if(l->kind<3)return za_same(p,v,row,l->image);
    unsigned q=z22_axis(row,p->io.rows,p->io.y0,p->io.y1,p->io.height);
    unsigned t=(unsigned)((int)v->qy-p->top*256);
    unsigned a=(q<t?q:t)>>8,b=((q>t?q:t)+255)>>8;
    if(b>=p->io.height)return 0;
    for(unsigned j=a;j<=b;j++){
        unsigned y=za_clipped(p->top+(int)j,v->key.h);
        if(memcmp(v->src+y*v->stride+p->first,l->alpha+j*p->io.pitch+p->pad,p->width))return 0;
    }
    return 1;
}
/* The lane and queue locks were claimed by the caller. Never lock or wait
 * on the render thread for a worker to return. */
static void c78_work(void *arg){
    struct c78_lane *l=arg;
    struct c78_stat *s=&c78_stats[l->phase][l->kind>=3];
    struct ca22_req r=l->strip.io;
    uint64_t start=c23_time();
    int rc=ioctl(zd_fd,_IOWR('H',50,struct ca22_req),&r);
    unsigned elapsed=(unsigned)(c23_time()-start);
    if(elapsed>s->peak)s->peak=elapsed;
    if(rc || r.seq<=c23_seq || r.seq<=c78_fence || r.seq>CA22_LIMIT ||
       r.fence!=0x5300u+r.seq || memcmp(&r,&l->strip.io,__builtin_offsetof(struct ca22_req,seq))){
        s->failed++;ZB_SET(c78_fault,1);
    }else{
        c78_fence=r.seq;s->done++;s->area+=r.rows*CA22_WIDTH;
        memset(l->validated,0,sizeof(l->validated));l->ready=1;
        if(elapsed>8000)ZB_SET(c78_fault,1);
    }
    ZB_SET(c78_lanes[l->kind>=3].lock,0);ZB_SET(c23_gate,0);
}
static int c78_sample(unsigned k,c78_ref ref,const uint8_t *sd,unsigned n,uint32_t *dst,unsigned flags){
    unsigned g=ZB_GET(c76_held),mask=k>=3;
    if(g<2 || g>4 || !sd || !dst || n>828 || n<(mask?64:96) ||
       !c23_window() || ZB_GET(c41_on) || ZB_GET(c78_fault))return 0;
    struct c78_stat *s=&c78_stats[g][mask];
    struct c78_lane *owner=c78_lanes+mask,*l=owner;
    unsigned tag=(z22_word(sd+52)*2654435761u ^ z22_word(sd+56)*2246822519u ^
                  n*65537u ^ k*131u ^ g*0x85ebca77u)|1;
    if(g!=ZB_GET(c79_phase[mask]) || (tag!=ZB_GET(c79_key[mask]) &&
       !(g==ZB_GET(c79_full[mask]) && tag==ZB_GET(c82_previous[mask])))){
        if(g==ZB_GET(c79_full[mask]))return 0;
        struct c79_hint *h=c79_hint+(tag>>26);
        if(h->stamp!=tag){h->stamp=tag;h->seen=1;return 0;}
        if(++h->seen<4)return 0;
        if(h->seen>4 && (++c79_tick[mask]&63))return 0;
    }
    ZB_ADD(s->seen);
    if(!l->image || (mask && !l->alpha))return 0;
    if(!zb_lock(&owner->lock)){ZB_ADD(s->locked);return 0;}
    int used=0;
    struct z22_view v={0};
    if(g!=ZB_GET(c76_held) || ZB_GET(c78_fault) || !c78_view(&v,sd,n,dst,k))goto end;
    s->eligible++;
    unsigned geometry=0,changed=0;
    for(unsigned j=s->submitted;j>0;j--){
        unsigned slot=mask+2*(j-1);
        l=c78_lanes+slot;
        if(!l->ready || l->phase!=g || l->kind!=k || n!=l->strip.n ||
           memcmp(&v.key,&l->strip.key,sizeof(v.key)))continue;
        if(!geometry){geometry=1;s->geometry++;}
        int row=za_line(&l->strip,v.qy);
        if(row>=0){
            if(!c78_same(l,&v,(unsigned)row)){changed=1;continue;}
            uint32_t *out=l->result+row*CA22_PITCH+l->strip.off;
            unsigned key=v.qy+1;
            if(l->validated[row]!=key || !(++l->checks&255)){
                if(l->validated[row]&0x80000000u)goto end;
                ref(sd,n,dst,flags);used=1;s->checked++;
                if(memcmp(dst,out,n*4)){
                    /* Only the first reference for this exact row may repair
                     * sparse rounding differences. A later discrepancy always
                     * disables reuse. No shortened or unverified copy. */
                    unsigned fixes=!l->validated[row]?c79_repair(out,dst,n):0;
                    if(fixes && !memcmp(dst,out,4*n)){
                        c79_fixed[slot][row]=fixes;c79_patch[g][mask]+=fixes;
                        l->validated[row]=key;
                    }else{s->diff++;l->validated[row]=key|0x80000000u;}
                }else l->validated[row]=key;
                goto end;
            }
            memcpy(dst,out,n*4);s->uses++;s->px+=n;
            if(j==1 && s->submitted==2){
                c82_reuses[g][mask]++;c82_px[g][mask]+=n;
                c82_fixed[g][mask]+=c79_fixed[slot][row];
            }
            if(n<=512)c79_short[g][mask]+=n;
            c79_corrected[g][mask]+=c79_fixed[slot][row];
            if(!l->strip.copy || (v.qy&255))s->filtered+=n;
            if(mask && out[n/2] && out[n/2]!=~0u)s->partial++;
            used=1;goto end;
        }
    }
    if(changed)s->stale++;
    if(s->submitted>=2 || v.key.h<16 || v.key.w<8 || (!mask && v.key.dx==65536 && !(v.qy&255) && (v.key.x&65535)==32768))goto end;
    uint64_t now=c23_time();
    if(now<owner->next || now<ZB_GET(c24_touch_until) || !zb_lock(&c23_gate))goto end;
    if(!c23_collect() || !c23_window() || c23_failed || c23_sent+c78_sent>=CA23_LIMIT-C72_RESERVE ||
       g!=ZB_GET(c76_held) || c78_fault){ZB_SET(c23_gate,0);goto end;}
    unsigned slot=mask+2*s->submitted;
    l=c78_lanes+slot;
    struct za_strip strip={.io={.input=(uintptr_t)l->image,.output=(uintptr_t)l->result,.tag=c78_sent+1}};
    int reason=za_plan(&strip,&v,n);
    if(reason || !ca22_valid(&strip.io) || strip.io.rows<8 ||
       strip.io.pitch*strip.io.height>C82_INPUT || strip.io.rows>ZA_ROWS || !strip.width){
        s->plan++;owner->next=now+500;ZB_SET(c23_gate,0);goto end;
    }
    if(mask)c78_mask_snapshot(l,&strip,&v);else za_snapshot(&strip,&v,l->image);
    l->ready=0;l->phase=g;l->kind=k;l->strip=strip;l->checks=0;owner->next=now+235000;
    c74_saved=0;c78_sent++;s->submitted++;s->rows+=strip.io.rows;
    memset(c79_fixed[slot],0,sizeof(c79_fixed[slot]));
    if(s->submitted==2)ZB_SET(c82_previous[mask],ZB_GET(c79_key[mask]));
    ZB_SET(c79_key[mask],tag);ZB_SET(c79_phase[mask],g);
    if(s->submitted==2)ZB_SET(c79_full[mask],g);
    dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),l,c78_work);
    return 0;
end:
    ZB_SET(owner->lock,0);return used;
}
static void c78_dump(void){
    for(unsigned g=2;g<=4;g++)for(unsigned m=0;m<=1;m++){
        struct c78_stat *s=&c78_stats[g][m];
        say("manet-z82: p=%u mask=%u previous=%u px=%u corrected=%u\n",
            g*2,m,c82_reuses[g][m],c82_px[g][m],c82_fixed[g][m]);
        say("manet-z79s: p=%u mask=%u short=%u patch=%u corrected=%u\n",
            g*2,m,c79_short[g][m],c79_patch[g][m],c79_corrected[g][m]);
        say("manet-z78: p=%u mask=%u seen=%u eligible=%u locked=%u plan=%u submitted=%u done=%u area=%u failed=%u peak=%u checked=%u diff=%u stale=%u uses=%u px=%u filtered=%u partial=%u geometry=%u rows=%u\n",
            g*2,m,s->seen,s->eligible,s->locked,s->plan,s->submitted,s->done,s->area,s->failed,s->peak,
            s->checked,s->diff,s->stale,s->uses,s->px,s->filtered,s->partial,s->geometry,s->rows);
    }
}
