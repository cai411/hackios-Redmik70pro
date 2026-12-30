/* Bound the worst channel difference using both quantizations. The CA
 * oracle rounds twice (<=1 total), GPU bilinear once (<=0.5). Moving the
 * tap by 384 in Q16 changes a channel by at most 255*384/65536 < 1.5.
 * Thus an integer difference of 3 is excluded for the two tested models. */
static unsigned zq_xbound;
static unsigned zq_grid(unsigned i,unsigned n,unsigned a,unsigned b,unsigned size){
    int64_t t=(int64_t)a*256+((uint64_t)(2*i+1)*(b-a+256)*128)/n;
    if(t<=32768)return 0;
    t-=32768;
    return t>(size-1)*65536u?(size-1)*65536u:(unsigned)t;
}
static unsigned zq_distance(unsigned a,unsigned b){return a>b?a-b:b-a;}
static int zq_fit(struct za_strip *p,const struct z22_view *v,unsigned n){
    const struct z22_key *k=&v->key;
    struct ca22_req *r=&p->io;
    unsigned edge=0,span=n-zbp_tail(v,n,&edge);
    float lo=z22_float(k->minx)*k->lx,hi=z22_float(k->maxx)*k->lx;
    unsigned best=385,bx=0,ex=0;
    /* The nearest endpoints and their lower neighbors bracket the CA
     * truncation phase. A padded first or last texel replicates the edge. */
    for(unsigned choice=0;choice<4;choice++){
        unsigned da=choice&1,db=choice>>1;
        if(r->x0<da || r->x1<db)continue;
        unsigned a=r->x0-da,b=r->x1-db;
        if(b<a)continue;
        unsigned peak=0;
        for(unsigned i=0;i<span;i++){
            int q=z22_q((int)((int64_t)k->x+(int64_t)i*k->dx),v->inv,lo,hi,k->w);
            if(q<0)return 4;
            int g=(int)zq_grid(i+p->off,CA22_WIDTH,a,b,r->width)+p->left*65536;
            if(g<0)g=0;
            if(g>(int)(k->w-1)*65536)g=(int)(k->w-1)*65536;
            if(zq_distance((unsigned)g>>8,(unsigned)q)>1){peak=385;break;}
            unsigned d=zq_distance((unsigned)g,(unsigned)q*256);
            if(d>peak)peak=d;
            if(peak>=best)break;
        }
        if(peak<best){best=peak;bx=a;ex=b;}
    }
    if(best>=384)return 4;
    zq_xbound=best;
    r->x0=bx;r->x1=ex;
    return 0;
}
static int zq_exact(const struct za_strip *p,unsigned q){
    int row=zbp_line(p,q);
    if(row<0)return -1;
    const struct ca22_req *r=&p->io;
    int g=(int)zq_grid((unsigned)row,r->rows,r->y0,r->y1,r->height)+p->top*65536;
    if(g<0)g=0;
    if(g>(int)(p->key.h-1)*65536)g=(int)(p->key.h-1)*65536;
    return zq_xbound+zq_distance((unsigned)g,q*256)<=384?row:-1;
}
/* Pick the better integer endpoint rounding for the predicted Y sweep.
 * No predicted value can authorize consumption. zq_exact does that later. */
static void zq_vertical(struct za_strip *p,const struct z22_view *v,double dy){
    struct ca22_req *r=&p->io;
    double step=dy*v->inv/256.;
    double origin=(double)v->y*v->inv/256.-step*.5;
    unsigned lead=(unsigned)((r->y0+p->top*256-origin)/step+.5);
    unsigned y0=r->y0,y1=r->y1,best=0,a=y0,b=y1;
    for(int da=-1;da<=1;da++)for(int db=-1;db<=1;db++){
        unsigned score=0;
        r->y0=y0+da;r->y1=y1+db;
        if(!ca22_valid(r))continue;
        for(unsigned j=0;j<r->rows;j+=3){
            double t=(double)v->y+dy*(lead+j);
            if(t<0. || t>2147483647.)continue;
            int q=z22_q((int)t,v->inv,0,(float)v->key.ly,v->key.h);
            if(q>=0 && zq_exact(p,(unsigned)q)==(int)j)score++;
        }
        if(score>best){best=score;a=r->y0;b=r->y1;}
    }
    r->y0=a;r->y1=b;
}
