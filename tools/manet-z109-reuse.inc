/* c78_lanes[0].lock protects this address-free admission history.
 * A match is permission to plan only. Keep separate fractional phases. */
struct c109_key {
    struct z22_key key;
    unsigned k,n,phase,serial;
    uint64_t first;
};
static struct c109_key c109_hist[512];
static struct {
    unsigned seen,cold,changed,later,fallback,blocked,packed,first,age[2],mode[2];
    unsigned tested,kind,width,x,step,bounds,adapt,exact;
} c109;
static int c109_recur(const struct z22_view *v,unsigned k,unsigned n,uint64_t now,
                      uint64_t start,unsigned serial,unsigned slot,int packed){
    unsigned phase=v->qy&255;
    unsigned h=(k*47+n)*131+v->key.w*43+v->key.h*59+phase*31+
               ((unsigned)v->key.x>>8)*7+(unsigned)v->key.dx;
    struct c109_key *p=c109_hist+((h*2654435761u)>>23);
    c109.seen++;
    if(packed)c109.packed++;
    if(!c109.first)c109.first=c108_relative(now);
    if(!p->first || p->n!=n || p->k!=k || p->phase!=phase ||
       memcmp(&p->key,&v->key,sizeof(v->key)) || now<p->first){
        *p=(struct c109_key){v->key,k,n,phase,serial,now};
    }
    uint64_t age=now-p->first;
    unsigned mode=0;
    if(age>=4000 && serial && p->serial && serial!=p->serial){c109.changed++;mode=1;}
    else if(age>=16667){c109.later++;mode=2;}
    else if(start && now>=start && now-start>=150000){c109.fallback++;mode=3;}
    else{c109.cold++;return 0;}
    c109.age[slot]=(unsigned)age;c109.mode[slot]=mode;return 1;
}
/* In a packed lane only 256 point-centred horizontal samples and two
 * vertical taps matter. Surface dimensions may vary across clipped views.
 * Require the same integer column, unit step, in-bounds live taps, exact
 * fractional phase and two byte-identical rows. No clamped edges. */
static int c109_geometry(const struct c78_lane *l,const struct z22_view *v,unsigned k,unsigned n){
    const struct z22_key *a=&v->key;
    c109.tested++;
    if(k!=l->kind || (k!=1 && k!=2)){c109.kind++;c95.kind++;return 0;}
    if(n!=256){c109.width++;c95.width++;return 0;}
    if(a->x!=l->strip.key.x){c109.x++;c95.axis++;return 0;}
    if(a->dx!=65536){c109.step++;c95.axis++;return 0;}
    if(v->y<32768 || l->strip.first+256+(k==1)>a->w || (v->qy>>8)+1>=a->h){
        c109.bounds++;c95.shape++;return 0;
    }
    if(memcmp(a,&l->strip.key,sizeof(*a)))c109.adapt++;else c109.exact++;
    return 1;
}
static void c109_dump_reuse(void){
    say("manet-z109: seen=%u cold=%u changed=%u later=%u fallback=%u blocked=%u packed=%u first=%u a0=%u m0=%u a1=%u m1=%u\n",
        c109.seen,c109.cold,c109.changed,c109.later,c109.fallback,c109.blocked,c109.packed,c109.first,
        c109.age[0],c109.mode[0],c109.age[1],c109.mode[1]);
    say("manet-z109g: tested=%u kind=%u width=%u x=%u step=%u bounds=%u adapt=%u exact=%u\n",
        c109.tested,c109.kind,c109.width,c109.x,c109.step,c109.bounds,c109.adapt,c109.exact);
}
