/* One in-flight request. The render thread copies the texture into za_src,
 * but never waits for a worker or a GPU fence. No CA pointers escape. */
struct zq_track {
    struct z22_key key;
    int y;
    unsigned n;
};
static struct zq_track zq_track;
static struct ca22_req zq_reply;
static unsigned zq_ready,zq_error,zq_pending,zq_learning,zq_matched,zq_dropped,zq_calls;
static uint64_t zq_us;
static struct {int dx,dy,y,top;unsigned count,rows;} zq_example[4];

static void zq_work(void *unused){
    struct ca22_req r=za_live.io;
    uint64_t begin=micros(mach_absolute_time());
    if(ZB_GET(zf_deadline)){
        zq_error=EBUSY;
    }else{
        int rc=ioctl(zd_fd,_IOWR('H',50,struct ca22_req),&r);
        zq_error=rc?(errno?(unsigned)errno:EBUSY):0;
    }
    zq_reply=r;
    zq_us=micros(mach_absolute_time())-begin;
    ZB_SET(zq_ready,1);
}
/* Only the render-side owner may publish a result or recycle a buffer. */
static int zq_collect(void){
    if(za_state!=1)return 1;
    if(!ZB_GET(zq_ready))return 0;
    struct za_stats *s=za_groups+1;
    struct ca22_req r=zq_reply;
    s->io_us+=zq_us;
    if(zq_us>za_worst)za_worst=(unsigned)zq_us;
    if(zq_us>8000)za_slow++;
    if(zq_error || r.seq<=za_seq || r.seq>CA22_LIMIT || r.fence!=0x5300+r.seq ||
       memcmp(&r,&za_live.io,__builtin_offsetof(struct ca22_req,seq))){
        za_errno=zq_error;za_failed++;s->failed++;za_state=0;
        return 1;
    }
    za_ok++;za_seq=r.seq;za_output+=r.rows*CA22_WIDTH;
    memset(za_used,0,sizeof(za_used));
    za_checks=0;za_uses=0;za_state=2;
    return 1;
}
/* Estimate the vertical increment across at least twelve requested rows.
 * The estimate predicts future work only. Never substitute a predicted
 * coordinate or a stale row for the actual one when returning pixels. */
static int zq_learn(const struct z22_view *v,unsigned n,double *dy,unsigned *count){
    const struct z22_key *k=&v->key;
    if(zq_track.n!=n || memcmp(&zq_track.key,k,sizeof(*k))){
        zq_track=(struct zq_track){*k,v->y,n};
        return 0;
    }
    int64_t delta=(int64_t)v->y-zq_track.y;
    if(delta<0)delta=-delta;
    int64_t steps=(delta+k->dx/2)/k->dx;
    if(steps<12)return 0;
    int64_t error=delta-steps*k->dx;
    if(steps>24 || error*2>k->dx || error*2<-(int64_t)k->dx){
        zq_track.y=v->y;
        return 0;
    }
    *dy=(double)delta/(double)steps;
    if(*dy<k->dx*.98 || *dy>k->dx*1.02){
        zq_track.y=v->y;
        return 0;
    }
    *count=(unsigned)steps;
    return 1;
}
static int zq_plan(struct za_strip *p,const struct z22_view *v,unsigned n,double dy){
    int reason=zbp_plan(p,v,n);
    if(reason)return reason;
    double step=dy*v->inv/256.;
    if(!(step>=16. && step<=512.))return 5;
    /* Leave enough work for other rendering threads while the GPU is busy.
     * Align to a later row in this same sweep, not to the clamped first row. */
    double start=(double)v->y*v->inv/256.-step*.5;
    double remain=(v->key.h*256.-start)/step;
    if(remain<128. || remain>100000.)return 5;
    unsigned lead=remain>1200.?384:remain>600.?192:48;
    unsigned rows=(unsigned)remain-lead;
    if(rows>ZA_ROWS)rows=ZA_ROWS;
    start+=lead*step;
    double stop=start+rows*step;
    if(start<0. || stop>(double)v->key.h*256.+1.)return 5;
    int y0=(int)(start+.5),y1=(int)(stop+.5)-256;
    if(y1<y0)return 5;
    p->top=za_floor(y0)-1;
    struct ca22_req *r=&p->io;
    r->rows=rows;
    r->y0=(unsigned)(y0-p->top*256);
    r->y1=(unsigned)(y1-p->top*256);
    r->height=2+((r->y1+255)>>8);
    return ca22_valid(r)?0:7;
}
static void zq_dump(void){
    say("manet-ca22c: sent=%u learning=%u pending=%u hit=%u outside=%u rows=%u\n",
        za_sent,zq_learning,zq_pending,zq_matched,zq_dropped,ZA_ROWS);
    for(unsigned i=0;i<zq_calls;i++)
        say("manet-ca22c: sample=%u dx=%d dy=%d y=%d span=%u top=%d rows=%u\n",i,
            zq_example[i].dx,zq_example[i].dy,zq_example[i].y,zq_example[i].count,
            zq_example[i].top,zq_example[i].rows);
}
