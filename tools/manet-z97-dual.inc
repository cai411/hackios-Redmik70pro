/* Only the down-gesture texture owner writes this state. The speculative
 * tag filter cannot authorize a hit. All live taps still pass c78_same. */
static unsigned c97_hold;
static struct {
    unsigned outside,phase,hit[2],uses[2],px[2],paired,distinct,reject,source;
    int first[2],end[2];
} c97;
static int c97_wide(const struct za_strip *a){
    return a->n>=512 && a->key.h>=1024 && a->io.height*2<a->key.h;
}
static int c97_outside(const struct za_strip *a,unsigned qy){
    int q=(int)qy-a->top*256;
    return q<0 || q>(int)(a->io.height-1)*256;
}
/* Match separated rows of the owned snapshot against the current view.
 * This is an admission hint, never a substitute for output verification. */
static int c97_source(const struct c78_lane *l,const struct z22_view *v){
    const struct za_strip *a=&l->strip;
    if(memcmp(&a->key,&v->key,sizeof(v->key)))return 0;
    for(unsigned j=1;j<=3;j++){
        unsigned row=a->io.rows*j/4;
        int q=a->top*256+(int)z22_axis(row,a->io.rows,a->io.y0,a->io.y1,a->io.height);
        if(q<0 || (unsigned)q>(a->key.h-1)*256)return 0;
        struct z22_view b=*v;b.qy=(unsigned)q;
        if(!za_same(a,&b,row,l->image))return 0;
    }
    return 1;
}
/* Position a second strip on the requested side, preserving the current
 * fractional sample. For a 4/3 step, three output rows span four texels.
 * Test the original coordinate after every adjustment. */
static int c97_plan(struct za_strip *dst,const struct za_strip *a,const struct z22_view *v,unsigned n){
    if(!c97_outside(a,v->qy))return 1;
    double step=(double)v->key.dx*v->inv/256.;
    if(step<8. || step>1024.)return 1;
    int lo=a->top,hi=lo+(int)a->io.height;
    int before=(int)v->qy<lo*256;
    int limit=before?lo:(int)v->key.h;
    int shift=(int)(ZA_ROWS-ZA_AHEAD+2)-(int)((limit*256.-v->qy)/step);
    if(shift>ZA_ROWS-ZA_AHEAD-4)shift=ZA_ROWS-ZA_AHEAD-4;
    if(shift<0)shift=0;
    shift-=shift%3;
    for(unsigned i=0;i<3;i++){
        int back=i==0?shift:i==1?0:-15;
        int q=(int)v->qy-(int)(step*back+(back<0?-.5:.5));
        if(q<0 || (unsigned)q>(v->key.h-1)*256)continue;
        struct z22_view b=*v;b.qy=(unsigned)q;
        struct za_strip p={.io={.input=dst->io.input,.output=dst->io.output,.tag=dst->io.tag}};
        if(za_plan(&p,&b,n) || p.io.rows<48 || p.io.pitch*p.io.height>C82_INPUT ||
           za_line(&p,v->qy)<0)continue;
        int end=p.top+(int)p.io.height;
        int left=p.top>lo?p.top:lo,right=end<hi?end:hi;
        int overlap=right>left?right-left:0;
        if(overlap*10>(int)p.io.height)continue;
        *dst=p;c97.distinct=p.io.height-overlap;
        return 0;
    }
    return 1;
}
static void c97_dump(void){
    say("manet-z96: shifted=0 gained=0 outside=%u phase=%u hit0=%u uses0=%u px0=%u hit1=%u uses1=%u px1=%u\n",
        c97.outside,c97.phase,c97.hit[0],c97.uses[0],c97.px[0],c97.hit[1],c97.uses[1],c97.px[1]);
    say("manet-z97: paired=%u distinct=%u rejected=%u source=%u first0=%d end0=%d first1=%d end1=%d\n",
        c97.paired,c97.distinct,c97.reject,c97.source,c97.first[0],c97.end[0],c97.first[1],c97.end[1]);
}
