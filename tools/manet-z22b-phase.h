/* Recover the original sampling phase when the first CA row has a negative
 * half-texel offset and has already been clamped to the top edge. The CPU
 * coordinate remains authoritative for each row, including replicated taps. */
#include "manet-z22a-stripe.h"

static int zbp_line(const struct za_strip *p,unsigned q){
    if(!q && p->top<0){
        unsigned y=z22_axis(0,p->io.rows,p->io.y0,p->io.y1,p->io.height);
        if((int)y+p->top*256<=0)return 0;
    }
    int i=za_line(p,q);
    if(i>=0){
        int y=(int)z22_axis((unsigned)i,p->io.rows,p->io.y0,p->io.y1,p->io.height)+p->top*256;
        if(y<0)y=0;
        if(y>(int)(p->key.h-1)*256)y=(int)(p->key.h-1)*256;
        /* X may already consume one Q8 step of the error budget. A
         * simultaneous one-step shift in Y can exceed the channel limit. */
        return y==(int)q?i:-1;
    }
    return i;
}

/* A fractional upper clamp can be inside the texture. A2D has no CA
 * clamp descriptor. Determine the longest constant suffix at that exact
 * Q8 texel. All earlier columns must still pass the normal grid check. */
static unsigned zbp_tail(const struct z22_view *v,unsigned n,unsigned *qx){
    const struct z22_key *k=&v->key;
    float lo=z22_float(k->minx)*k->lx,hi=z22_float(k->maxx)*k->lx;
    int q=z22_q(0,1.f,hi,hi,k->w);
    if(q<0 || q>=(int)(k->w-1)*256 || !(lo<=hi))return 0;
    unsigned t=0;
    for(;t<n;t++){
        int x=(int)((int64_t)k->x+(int64_t)(n-1-t)*k->dx);
        if(z22_q(x,v->inv,lo,hi,k->w)!=q)break;
        if(t>=127)return 0;
    }
    *qx=(unsigned)q;
    return t;
}
static unsigned zbp_mix(unsigned a,unsigned b,unsigned f){
    return (a*(256-f)+b*f+128)>>8;
}
static uint32_t zbp_edge(const struct z22_view *v,unsigned x){
    unsigned column=x>>8,row=v->qy>>8;
    const uint8_t *a=v->src+v->stride*row+column*4;
    const uint8_t *b=row+1<v->key.h?a+v->stride:a;
    uint32_t value=0;
    for(unsigned i=0;i<4;i++){
        unsigned l=zbp_mix(a[i],b[i],v->qy&255);
        unsigned r=zbp_mix(a[i+4],b[i+4],v->qy&255);
        value|=(uint32_t)zbp_mix(l,r,x&255)<<(8*i);
    }
    return value;
}
static int zbp_plan(struct za_strip *p,const struct z22_view *v,unsigned n){
    int reason=za_plan(p,v,n);
    if(reason==4){
        unsigned qx;
        if(!zbp_tail(v,n,&qx))return reason;
        struct z22_view full=*v;
        full.key.maxx=0x3f800000u;
        reason=za_plan(p,&full,n);
        p->key=v->key;
        p->copy=0;
    }
    if(reason || v->key.h<16)return reason;
    double centre=(double)v->y*v->inv/256.;
    double step=(double)v->key.dx*v->inv/256.;
    if(!(centre>=-16384. && centre<v->key.h*256. && step>=16. && step<=256.01))return 0;
    /* Move the rectangle to the unclipped phase. Prepend a duplicate row
     * for negative coordinates. Leave a lower tap for upscaling as well.
     * Revalidate buffer limits after adding either row. */
    struct za_strip shifted=*p;
    struct ca22_req *r=&shifted.io;
    unsigned before=centre>128.?(unsigned)((centre-128.)/step):0;
    if(before>ZA_AHEAD)before=ZA_AHEAD;
    double origin=centre-step*(before+.5);
    int y0=(int)(origin+(origin<0.?-.5:.5));
    double end=origin+step*r->rows;
    int span=(int)(end+(end<0.?-.5:.5))-y0;
    if(span<256)return 0;
    int y1=y0+span-256;
    shifted.top=za_floor(y0)-1;
    r->y0=(unsigned)(y0-shifted.top*256);
    r->y1=(unsigned)(y1-shifted.top*256);
    r->height=1+((r->y1+255)>>8)+(step<256.);
    if(shifted.top+(int)r->height<=0)return 0;
    if(ca22_valid(r) && (v->qy || zbp_line(&shifted,0)>=0))*p=shifted;
    return 0;
}
