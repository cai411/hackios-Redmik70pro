/* CA22 admission, serialized by the texture owner. No producer address or
 * pixels survive in this table. A table hit only permits planning a strip. */
struct c95_hint {
    struct z22_key key;
    unsigned kind,n,qy,draw,seen;
};
static struct c95_hint c95_history[4096];
struct c95_stat {
    unsigned observed,repeat,cross,same,collision,selected,kind,width,shape,axis,grid,covered,canonical;
};
static struct c95_stat c95;
static int c95_repeated(const struct z22_view *v,unsigned k,unsigned n,unsigned draw){
    const struct z22_key *key=&v->key;
    unsigned h=(v->qy*2246822519u) ^ ((unsigned)key->x*2654435761u) ^
        ((unsigned)key->dx*3266489917u) ^ (n*65537u) ^ (k*29u) ^
        (key->w*4099u+key->h) ^ key->weight ^ key->minx ^ key->maxx;
    struct c95_hint *p=c95_history+((h^(h>>10)^(h>>20))&4095);
    c95.observed++;
    if(!p->seen || p->kind!=k || p->n!=n || p->qy!=v->qy || memcmp(key,&p->key,sizeof(*key))){
        if(p->seen)c95.collision++;
        *p=(struct c95_hint){*key,k,n,v->qy,draw,1};
        return 0;
    }
    p->seen++;c95.repeat++;
    if(draw && p->draw && draw!=p->draw){c95.cross++;return 1;}
    if(!p->draw && draw)p->draw=draw;
    /* Unbound or repeated spans inside one draw must recur four times
     * with an identical source row and complete sampling geometry. */
    if(p->seen>=4){c95.same++;return 1;}
    return 0;
}
/* Different projected X clamps may still select exactly the same taps.
 * Compare every horizontal Q8 coordinate, never just the endpoints. */
static int c95_geometry(const struct c78_lane *l,const struct z22_view *v,unsigned k,unsigned n){
    if(l->kind!=k){c95.kind++;return 0;}
    if(l->strip.n!=n){c95.width++;return 0;}
    const struct z22_key *a=&l->strip.key,*b=&v->key;
    if(!memcmp(a,b,sizeof(*a)))return 1;
    if(a->w!=b->w || a->h!=b->h || a->lx!=b->lx || a->ly!=b->ly){c95.shape++;return 0;}
    if(k || a->weight!=b->weight || a->x!=b->x || a->dx!=b->dx){c95.axis++;return 0;}
    float la=z22_float(a->minx)*a->lx,ha=z22_float(a->maxx)*a->lx;
    float lb=z22_float(b->minx)*b->lx,hb=z22_float(b->maxx)*b->lx;
    for(unsigned i=0;i<n;i++){
        int x=(int)((int64_t)b->x+(int64_t)b->dx*i);
        int old=z22_q(x,v->inv,la,ha,a->w);
        if(old<0 || old!=z22_q(x,v->inv,lb,hb,b->w)){c95.axis++;return 0;}
    }
    c95.canonical++;return 1;
}
static void c95_dump(void){
    say("manet-z95: observed=%u repeat=%u cross=%u same=%u collision=%u selected=%u kind=%u width=%u shape=%u axis=%u grid=%u covered=%u canonical=%u\n",
        c95.observed,c95.repeat,c95.cross,c95.same,c95.collision,c95.selected,
        c95.kind,c95.width,c95.shape,c95.axis,c95.grid,c95.covered,c95.canonical);
    for(unsigned i=0;i<2;i++){
        const struct c78_lane *l=c78_lanes+2*i;
        if(l->phase!=4 || !l->ready)continue;
        const struct za_strip *a=&l->strip;
        say("manet-z95t: slot=%u kind=%u n=%u w=%u h=%u x=%u dx=%u rows=%u\n",
            i,l->kind,a->n,a->key.w,a->key.h,(unsigned)a->key.x,(unsigned)a->key.dx,a->io.rows);
    }
}
