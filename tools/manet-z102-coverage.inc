/* One synchronous polygon at a time under c23_gate. Each row is updated
 * under its existing c76 row lock. Do not credit holes, repeated writes,
 * unrelated CPU work or the transparent full-screen background. */
struct c102_row { unsigned owner; unsigned short l,r; unsigned n,short_px; };
struct c102_stat {
    unsigned jobs,joined,rect,all_gpu,used,mixed,short_px,unhandled,irregular;
    unsigned task,draw,x,y,w,h,pixels,blend;
};
static struct c102_row c102_rows[1792];
static struct c102_stat c102_stats[5];
static unsigned c102_bad,c102_l,c102_r,c102_t,c102_b;
static unsigned c102_edge(float x,unsigned limit){
    return x<=0?0:x>=limit?limit:(unsigned)(x+0.5f);
}
static void c102_open(const struct c50_tag *t,const struct c40_vertex *v,unsigned n){
    c102_bad=0;c102_l=828;c102_r=0;c102_t=t->height;c102_b=0;
    if(n!=4)return;
    unsigned x[4],y[4],mask=0;
    for(unsigned i=0;i<4;i++){
        x[i]=c102_edge(v[i].x,828);y[i]=c102_edge(v[i].y,t->height);
        if(x[i]<c102_l)c102_l=x[i];
        if(x[i]>c102_r)c102_r=x[i];
        if(y[i]<c102_t)c102_t=y[i];
        if(y[i]>c102_b)c102_b=y[i];
    }
    for(unsigned i=0;i<4;i++){
        if((x[i]==c102_l || x[i]==c102_r) && (y[i]==c102_t || y[i]==c102_b))
            mask|=1u<<((x[i]==c102_r)+2*(y[i]==c102_b));
    }
    if(mask!=15)c102_r=0;
}
static void c102_row_done(unsigned draw,unsigned x,unsigned y,unsigned n,unsigned small){
    struct c102_row *r=c102_rows+y;
    if(r->owner!=draw)*r=(struct c102_row){draw,x,x+n,0,0};
    else if(x==r->r)r->r+=n;
    else if(x+n==r->l)r->l=x;
    else ZB_SET(c102_bad,1);
    r->n+=n;r->short_px+=small;
}
static void c102_join(struct c50_tag t,unsigned used,unsigned mixed,int ok){
    struct c102_stat *s=c102_stats+t.phase76;
    s->jobs++;
    if(!ok || !mixed || !used || used!=c76_count || ZB_GET(c102_bad)){
        s->unhandled++;return;
    }
    unsigned total=0,small=0,rect=c102_l<c102_r && c102_t<c102_b;
    for(unsigned y=0;y<t.height;y++){
        struct c102_row *r=c102_rows+y;
        int expected=y>=c102_t && y<c102_b;
        if(r->owner!=t.polygon){if(expected)rect=0;continue;}
        if(!expected || r->l!=c102_l || r->r!=c102_r || r->n!=r->r-r->l)rect=0;
        total+=r->n;small+=r->short_px;
    }
    if(total<used){s->unhandled++;return;}
    s->joined++;
    if(!rect || total!=(c102_r-c102_l)*(c102_b-c102_t)){s->irregular++;return;}
    s->rect++;s->all_gpu+=used==total;
    s->used+=used;s->mixed+=mixed;s->short_px+=small;
    if(mixed>s->blend){
        s->task=t.task;s->draw=t.polygon;s->x=c102_l;s->y=c102_t;
        s->w=c102_r-c102_l;s->h=c102_b-c102_t;s->pixels=used;s->blend=mixed;
    }
}
static void c102_dump(void){
    for(unsigned p=2;p<=4;p++){
        struct c102_stat *s=c102_stats+p;
        say("manet-z102: p=%u jobs=%u joined=%u rect=%u all_gpu=%u used=%u mixed=%u short=%u unhandled=%u irregular=%u\n",
            2*p,s->jobs,s->joined,s->rect,s->all_gpu,s->used,s->mixed,s->short_px,s->unhandled,s->irregular);
        say("manet-z102b: p=%u task=%u draw=%u x=%u y=%u w=%u h=%u pixels=%u blend=%u\n",
            2*p,s->task,s->draw,s->x,s->y,s->w,s->h,s->pixels,s->blend);
    }
}
