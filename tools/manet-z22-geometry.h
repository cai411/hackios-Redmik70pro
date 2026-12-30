/* CA mode 5 maps row centres in signed Q16, with Q8 interpolation weights.
 * A2D accepts a Q8 source rectangle whose last texel is inclusive. */
#include "manet-z22-abi.h"
struct z22_key {
    unsigned w,h,lx,ly,weight,minx,maxx;
    int x,dx;
};
struct z22_view {
    struct z22_key key;
    const uint8_t *src;
    uint64_t stride;
    int y,dy;
    unsigned dw;
    float inv;
    unsigned qy;
};
static unsigned z22_word(const uint8_t *p){
    unsigned v;memcpy(&v,p,4);return v;
}
static float z22_float(unsigned v){
    float f;memcpy(&f,&v,4);return f;
}
static const uint8_t *z22_ptr(const uint8_t *p){
    const uint8_t *v;memcpy(&v,p,sizeof(v));return v;
}
static int z22_q(int x,float inv,float lo,float hi,unsigned n){
    float t=(float)x*inv;
    if(!(t>=-2147483648.f && t<2147483648.f && lo>=-2147483648.f &&
         hi<2147483648.f && lo<=hi))return -1;
    t=(float)(int)t;
    t=t<lo?lo:t>hi?hi:t;
    return t<=32768.f?0:t>=(float)((n-1)*65536+32768)?(int)((n-1)*256):((int)t-32768)>>8;
}
static int z22_view_row(struct z22_view *v,const uint8_t *sd,uint32_t *dst){
    const uint8_t *p=z22_ptr(sd),*m=z22_ptr(sd+16),*d=z22_ptr(sd+24);
    if(!p || !m || !d || !dst)return 0;
    struct z22_key *k=&v->key;
    v->src=z22_ptr(p);
    memcpy(&v->stride,p+16,8);
    k->lx=z22_word(p+32);k->ly=z22_word(p+36);
    k->w=1+(k->lx>>16);k->h=1+(k->ly>>16);
    k->weight=z22_word(m+12);
    v->dw=z22_word(d+12);
    k->x=(int)z22_word(sd+52);k->dx=(int)z22_word(sd+56);
    v->y=(int)z22_word(sd+60);v->dy=(int)z22_word(sd+64);
    k->minx=z22_word(sd+84);k->maxx=z22_word(sd+92);
    if(!v->src || k->w>4096 || k->h>4096 || v->stride<4*k->w || v->stride>65536 ||
       k->w!=z22_word(p+24) || k->h!=z22_word(p+28))return 0;
    uintptr_t a=(uintptr_t)v->src,b=(uintptr_t)dst;
    if(a<=b?b-a<v->stride*k->h:a-b<CA22_WIDTH*4)return 0;
    float w=z22_float(k->weight);
    if(!(w>=0.0001f && w<=10000.f) || v->dy || z22_float(v->dw)!=0 || k->dx<=0 ||
       (int64_t)k->x+(int64_t)k->dx*(CA22_WIDTH-1)>2147483647)return 0;
    v->inv=1.f/w;
    int q=z22_q(v->y,v->inv,z22_float(z22_word(sd+88))*(float)k->ly,
                z22_float(z22_word(sd+96))*(float)k->ly,k->h);
    if(q<0)return 0;
    v->qy=(unsigned)q;
    return 1;
}
/* Compare actual CA taps against the predicted device grid. No source pixel
 * is read here. Allow at most one Q8 weight step at either axis. */
static unsigned z22_axis(unsigned i,unsigned n,unsigned a,unsigned b,unsigned size){
    unsigned q=a+(unsigned)(((uint64_t)(2*i+1)*(b+256-a))/(2*n));
    unsigned max=(size-1)*256;
    return q<128?0:q-128>max?max:q-128;
}
static int z22_line(const struct ca22_req *r,unsigned q){
    unsigned span=r->y1+256-r->y0;
    if(q+128<r->y0)return -1;
    unsigned i=(unsigned)((uint64_t)(q+128-r->y0)*r->rows/span);
    if(i>=r->rows)i=r->rows-1;
    if(!q)i=0;
    if(q==(r->height-1)*256)i=r->rows-1;
    unsigned y=z22_axis(i,r->rows,r->y0,r->y1,r->height);
    return y<=q+1 && q<=y+1?(int)i:-1;
}
static int z22_plan(const struct z22_view *v,struct ca22_req *r){
    const struct z22_key *k=&v->key;
    double step=(double)k->dx*v->inv/256.,base=(double)k->x*v->inv/256.-step*.5;
    if(step<8. || step>1024. || base< -1. || base>k->w*256.)return 0;
    double end=base+step*CA22_WIDTH-256.;
    if(end<0. || end>(k->w-1)*256.+1.)return 0;
    r->x0=base>0?(unsigned)(base+.5):0;
    r->x1=(unsigned)(end+.5);
    if(r->x1>(k->w-1)*256)r->x1=(k->w-1)*256;
    if(r->x0>r->x1)return 0;
    r->width=k->w;r->height=k->h;r->pitch=(k->w+15)&~15u;
    if(r->pitch*r->height>CA22_PIXELS)return 0;
    float lo=z22_float(k->minx)*(float)k->lx,hi=z22_float(k->maxx)*(float)k->lx;
    for(unsigned i=0;i<CA22_WIDTH;i++){
        int x=z22_q((int)((int64_t)k->x+(int64_t)i*k->dx),v->inv,lo,hi,k->w);
        int g=(int)z22_axis(i,CA22_WIDTH,r->x0,r->x1,k->w);
        if(x<0 || g>x+1 || x>g+1)return 0;
    }
    /* Prefer natural full-surface scaling, including 1:1. When CA translates
     * the surface, shift the grid to the observed phase of the first row. */
    unsigned rows=(unsigned)((double)k->h*256./step+.5);
    r->y0=0;r->y1=(k->h-1)*256;
    if(rows && rows<=1792){
        r->rows=rows;
        if(z22_line(r,v->qy)>=0)return 1;
    }
    double start=v->qy+128.-step*.5;
    if(start<0.)return 0;
    unsigned above=(unsigned)(start/step);
    if(above>896)above=896;
    start-=above*step;
    if(start>k->h*256.)return 0;
    rows=(unsigned)((k->h*256.-start)/step);
    if(rows>1792)rows=1792;
    if(rows<16 || start+rows*step<256.)return 0;
    r->y0=(unsigned)(start+.5);r->y1=(unsigned)(start+rows*step-256.+.5);r->rows=rows;
    return r->y0<=r->y1 && r->y1<=(k->h-1)*256 && z22_line(r,v->qy)>=0;
}
