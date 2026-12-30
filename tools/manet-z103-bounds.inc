/* Intersect the rasterizer clip in render coordinates before converting to
 * the allocation-relative coordinates used by the joined span validator.
 * The projection only affects admission hints and accounting. Every write
 * remains bounded by the worker's live span, never the projected bounds. */
struct c103_rect {unsigned valid,l,t,r,b,shift,clip;};
struct c103_stat {unsigned joined,shift,clip,shape,x,y,missing,translated;};
static struct c103_stat c103_stats[5];
static struct c103_rect c103_current;
static struct c103_rect c103_project(const struct c50_tag *t,const struct c40_vertex *v,
                                    unsigned n,const uint8_t *state){
    struct c103_rect empty={0};
    if(!t || !v || n!=4 || !state || !t->image || !t->height || t->width!=828)return empty;
    const uint8_t *ctx=(const uint8_t *)c40_ptr(state);
    if(!ctx || c40_ptr(ctx+0xa38)!=t->image || c40_ptr(ctx+0xa48)!=3312)return empty;
    int b[4],clip[4];memcpy(b,ctx+0xa60,16);memcpy(clip,state+0x110,16);
    if((int64_t)b[1]-b[0]!=828 || (int64_t)b[3]-b[2]!=t->height ||
       b[0]<-16384 || b[1]>16384 || b[2]<-16384 || b[3]>16384 ||
       clip[2]<=clip[0] || clip[3]<=clip[1])return empty;
    float l=16384,r=-16384,top=16384,bot=-16384;
    for(unsigned i=0;i<4;i++){
        float x=v[i].x,y=v[i].y;
        if(v[i].w!=1 || !(x>=-16384 && x<=16384 && y>=-16384 && y<=16384))return empty;
        if(x<l)l=x;if(x>r)r=x;
        if(y<top)top=y;if(y>bot)bot=y;
    }
    unsigned mask=0;
    for(unsigned i=0;i<4;i++){
        if((v[i].x!=l && v[i].x!=r) || (v[i].y!=top && v[i].y!=bot))return empty;
        mask|=1u<<((v[i].x==r)+2*(v[i].y==bot));
    }
    if(mask!=15)return empty;
    unsigned cut=l<clip[0] || r>clip[2] || top<clip[1] || bot>clip[3];
    if(l<clip[0])l=clip[0];if(r>clip[2])r=clip[2];
    if(top<clip[1])top=clip[1];if(bot>clip[3])bot=clip[3];
    if(l>=r || top>=bot)return empty;
    struct c103_rect q={1,c102_edge(l-b[0],828),c102_edge(top-b[2],t->height),
        c102_edge(r-b[0],828),c102_edge(bot-b[2],t->height),b[0]!=0 || b[2]!=0,cut};
    if(q.l>=q.r || q.t>=q.b)return empty;
    return q;
}
static int c103_intersects(struct c103_rect q,const struct c40_vertex *v,unsigned n){
    if(!q.valid || (!q.shift && !q.clip))return c91_intersects(v,n);
    struct c40_vertex local[4]={{.x=q.l,.y=q.t,.w=1},{.x=q.r,.y=q.t,.w=1},
                                {.x=q.r,.y=q.b,.w=1},{.x=q.l,.y=q.b,.w=1}};
    return c91_intersects(local,4);
}
static void c103_bounds(const struct c50_tag *t,const struct c40_vertex *v,unsigned n,struct c103_rect q){
    c102_open(t,v,n);
    c103_current=q;
    if(q.valid){c102_l=q.l;c102_t=q.t;c102_r=q.r;c102_b=q.b;}
}
static unsigned c103_batches,c103_batched,c103_reuse;
static void c103_dump(void){
    say("manet-z103c: batches=%u rows=%u reuse=%u\n",c103_batches,c103_batched,c103_reuse);
    for(unsigned p=2;p<=4;p++){
        struct c103_stat *s=c103_stats+p;
        say("manet-z103: p=%u joined=%u shift=%u clip=%u shape=%u x=%u y=%u missing=%u translated=%u\n",
            p*2,s->joined,s->shift,s->clip,s->shape,s->x,s->y,s->missing,s->translated);
    }
}
