/* Keep the z22 ABI. Locate a CA span inside an 828-pixel A2D target.
 * Columns outside the texture replicate its first/last texel. A short
 * strip bounds snapshot cost even for large backing images and animations. */
#include "manet-z22-geometry.h"
enum { ZA_ROWS=256, ZA_AHEAD=12 };
struct za_strip {
    struct z22_key key;
    struct ca22_req io;
    int left,top;
    unsigned n,off,first,width,pad,copy;
};
static int za_floor(int a){return a>=0?a/256:-((255-a)/256);}
static unsigned za_clipped(int a,unsigned n){
    return a<0?0:(unsigned)a>=n?n-1:(unsigned)a;
}
static int za_line(const struct za_strip *p,unsigned q){
    int a=(int)q-p->top*256;
    if(a<0 || a>(int)(p->io.height-1)*256)return -1;
    return z22_line(&p->io,(unsigned)a);
}
static int za_plan(struct za_strip *p,const struct z22_view *v,unsigned n){
    const struct z22_key *k=&v->key;
    struct ca22_req *r=&p->io;
    if(n<513 || n>CA22_WIDTH)return 1;
    double step=(double)k->dx*v->inv/256.;
    double origin=(double)k->x*v->inv/256.-step*.5;
    if(step<8. || step>1024. || origin< -262144. || origin>k->w*256.)return 2;
    p->key=*k;p->n=n;
    unsigned off=(CA22_WIDTH-n)/2;
    p->off=off;
    double a=origin-off*step;
    int start=(int)(a+(a<0?-.5:.5)),end=(int)(a+step*CA22_WIDTH+.5)-256;
    p->left=za_floor(start);
    int right=za_floor(end+255);
    if(right<p->left || right-p->left>=4096 || right<0 || p->left>=(int)k->w)return 3;
    r->width=(unsigned)(right-p->left+1);
    r->pitch=(r->width+15)&~15u;
    r->x0=(unsigned)(start-256*p->left);
    r->x1=(unsigned)(end-256*p->left);
    p->pad=p->left<0?(unsigned)-p->left:0;
    p->first=za_clipped(p->left,k->w);
    p->width=za_clipped(right,k->w)-p->first+1;
    if(p->width+p->pad>r->width)return 3;
    float lo=z22_float(k->minx)*(float)k->lx,hi=z22_float(k->maxx)*(float)k->lx;
    int first=-1;
    p->copy=1;
    for(unsigned i=0;i<n;i++){
        int x=z22_q((int)((int64_t)k->x+(int64_t)i*k->dx),v->inv,lo,hi,k->w);
        int g=(int)z22_axis(i+off,CA22_WIDTH,r->x0,r->x1,r->width)+p->left*256;
        if(g<0)g=0;
        if(g>(int)(k->w-1)*256)g=(int)(k->w-1)*256;
        if(x<0 || g>x+1 || x>g+1)return 4;
        if(!i)first=x;
        if((x&255) || x!=first+(int)i*256)p->copy=0;
    }
    /* Position the caller 12 rows into the block whenever possible. Keep
     * slightly inexact unit steps from causing a different phase every row. */
    if(step>=255.99 && step<=256.01)step=256.;
    /* A clamped first texel hides the original sub-texel centre. Keep
     * the natural scale phase for the rest of an upsampled surface. */
    double base=!v->qy && step<256.?0.:v->qy+128.-step*.5;
    unsigned before=base>0?(unsigned)(base/step):0;
    if(before>ZA_AHEAD)before=ZA_AHEAD;
    base-=before*step;
    double extent=(k->h*256.-base)/step;
    if(extent<0. || extent>200000.)return 5;
    unsigned rows=extent>ZA_ROWS?ZA_ROWS:(unsigned)extent+1;
    unsigned capacity=CA22_PIXELS/r->pitch;
    if(capacity<4)return 5;
    unsigned limit=(unsigned)((capacity-2)*256./step);
    if(rows>limit)rows=limit;
    if(rows<=before || rows*step<256.)return 5;
    int y0=(int)(base+(base<0?-.5:.5)),y1=(int)(base+rows*step+.5)-256;
    p->top=za_floor(y0);
    int bottom=za_floor(y1+255);
    if(bottom<p->top || bottom-p->top>=4096)return 5;
    r->height=(unsigned)(bottom-p->top+1);
    r->rows=rows;r->y0=(unsigned)(y0-256*p->top);r->y1=(unsigned)(y1-256*p->top);
    if(za_line(p,v->qy)<0)return 6;
    return ca22_valid(r)?0:7;
}
static void za_snapshot(const struct za_strip *p,const struct z22_view *v,uint32_t *image){
    for(unsigned j=0;j<p->io.height;j++){
        unsigned y=za_clipped(p->top+(int)j,v->key.h);
        uint32_t *row=image+j*p->io.pitch;
        memcpy(row+p->pad,v->src+y*v->stride+4*p->first,p->width*4);
        for(unsigned i=0;i<p->pad;i++)row[i]=row[p->pad];
        unsigned last=p->pad+p->width;
        for(unsigned i=last;i<p->io.width;i++)row[i]=row[last-1];
        memset(row+p->io.width,0,4*(p->io.pitch-p->io.width));
    }
}
static int za_same(const struct za_strip *p,const struct z22_view *v,unsigned row,
                   const uint32_t *image){
    unsigned q=z22_axis(row,p->io.rows,p->io.y0,p->io.y1,p->io.height);
    unsigned t=(unsigned)((int)v->qy-p->top*256);
    unsigned a=(q<t?q:t)>>8,b=((q>t?q:t)+255)>>8;
    if(b>=p->io.height)return 0;
    for(unsigned j=a;j<=b;j++){
        unsigned y=za_clipped(p->top+(int)j,v->key.h);
        if(memcmp(v->src+y*v->stride+4*p->first,image+j*p->io.pitch+p->pad,p->width*4))return 0;
    }
    return 1;
}
