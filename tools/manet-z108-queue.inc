/* One bounded reservation of texture slot zero during the control-center
 * gesture. The texture lane lock protects this object and all its counters.
 * No callback pointer, descriptor, producer memory or destination survives. */
enum { C108_TTL=33334 };
static unsigned zc_reject[6];
static unsigned c108_pending;
static struct {
    unsigned cooldown,touch,live,whole,panel,other,collect,closed,failed,budget,phase,plan,waiting,direct;
    unsigned saved,drained,expired,canceled,retries,busy,unready;
    unsigned repeat,save,submit,check,use,delay,cost;
    uint64_t then;
    unsigned tag,flag,kind;
    struct za_strip strip;
} c108;
static unsigned c108_relative(uint64_t now){
    uint64_t base=ZB_GET(c56_base[3]);
    return now>base?(unsigned)(now-base):0;
}
static int c108_open(unsigned k){
    return ZB_GET(c76_held)==4 && ZB_GET(c56_phase)==4 && ZB_GET(zc_group)==2 &&
           !ZB_GET(c78_fault) && !ZB_GET(zc_reject[k]) && !c78_stats[4][0].submitted;
}
static int c108_valid(const struct za_strip *p){
    return ca22_valid(&p->io) && p->width==256 && p->io.rows>=64 &&
           p->io.rows<=ZA_ROWS && p->io.height*p->io.pitch<=C82_INPUT;
}
/* Called only after acquiring the hardware queue. 1 transfers the lock,
 * 0 releases it for a later retry, -1 releases it and refuses this input. */
static int c108_admit(unsigned k,int retry){
    int result=-1;
    if(!c23_collect()){
        if(retry)c108.unready++;else c108.collect++;
        result=0;
    }else if(!c23_window() || ZB_GET(c41_on)){if(!retry)c108.closed++;}
    else if(c23_failed){if(!retry)c108.failed++;}
    else if(c23_sent+c78_sent>=CA23_LIMIT-C72_RESERVE){if(!retry)c108.budget++;}
    else if(!c108_open(k)){if(!retry)c108.phase++;}
    else return 1;
    ZB_SET(c23_gate,0);return result;
}
static void c108_send(struct za_strip strip,unsigned k,unsigned tag,unsigned flagged,uint64_t now){
    struct c78_lane *l=c78_lanes;
    c108.submit=c108_relative(now);
    c106_age=(unsigned)(now-c106_wait);
    c106_selected++;c107p.selected_flag=flagged;
    c95.selected++;c97.first[0]=strip.top;c97.end[0]=strip.top+(int)strip.io.height;
    l->packed=1;
    c108_publish(l,c78_stats[4],strip,4,k,tag,now);
}
/* Try the existing fast path first. If another job holds the queue, the
 * current row still falls back. Only the private snapshot can be deferred. */
static int c108_offer(const struct z22_view *v,unsigned k,unsigned tag,unsigned flags,uint64_t now){
    struct c78_lane *l=c78_lanes;
    if(c106_repeat==1)c108.repeat=c108_relative(now);
    if(ZB_GET(c108_pending)){c108.waiting++;return 0;}
    if(now<ZB_GET(c24_touch_until)){c108.touch++;return 0;}
    int grant=0;
    if(now<l->next)c108.cooldown++;
    else if(!zb_lock(&c23_gate)){
        unsigned p=c50_current.polygon;
        if(p && p==ZB_GET(c76_owner))c108.live++;
        else if(p && p==ZB_GET(c100_owner))c108.whole++;
        else if(p && p==ZB_GET(c87_owner))c108.panel++;
        else c108.other++;
    }else{
        grant=c108_admit(k,0);
        if(grant<0)return 0;
    }
    if(!grant && (c108.saved || !c108_open(k) || !c23_window() || ZB_GET(c41_on) ||
                  (l->next>now && l->next-now>=C108_TTL)))return 0;
    /* Tag 1 is a placeholder only. Read the shared sequence under c23_gate. */
    struct za_strip strip={.io={.input=(uintptr_t)l->image,.output=(uintptr_t)l->result,
                                 .tag=grant?c78_sent+1:1}};
    if(c106_plan(&strip,v) || !c108_valid(&strip)){
        if(grant){c108.plan++;c78_stats[4][0].plan++;ZB_SET(c23_gate,0);}
        return 0;
    }
    l->ready=0;
    uint64_t start=c23_time();
    c106_snapshot(l,&strip,v);
    if(grant){
        uint64_t t=c23_time();
        if(!c108_open(k) || !c23_window() || ZB_GET(c41_on) || t<ZB_GET(c24_touch_until)){
            c108.phase++;ZB_SET(c23_gate,0);return 0;
        }
        c108.direct++;c108_send(strip,k,tag,!!flags,t);return 1;
    }
    c108.then=start;c108.save=c108_relative(start);c108.cost=(unsigned)(c23_time()-start);
    c108.saved++;c108.strip=strip;c108.kind=k;c108.tag=tag;c108.flag=!!flags;
    ZB_SET(c108_pending,1);return 0;
}
/* Return 1 only on transfer of both locks to c78_work. Never spin, sleep
 * or call the producer. The ordinary lookup still audits both source taps. */
static int c108_retry(void){
    if(!ZB_GET(c108_pending))return 0;
    uint64_t now=c23_time();
    c108.retries++;
    if(!c108_open(c108.kind) || !c23_window())goto cancel;
    if(now<c108.then || now-c108.then>=C108_TTL)goto expire;
    if(now<c78_lanes->next || now<ZB_GET(c24_touch_until) || ZB_GET(c41_on))return 0;
    if(!zb_lock(&c23_gate)){c108.busy++;return 0;}
    int grant=c108_admit(c108.kind,1);
    if(grant<0)goto cancel;
    if(!grant)return 0;
    c108.strip.io.tag=c78_sent+1;
    now=c23_time();
    if(now<c108.then || now-c108.then>=C108_TTL){ZB_SET(c23_gate,0);goto expire;}
    if(!c108_valid(&c108.strip) || !c108_open(c108.kind) || !c23_window() ||
       now<ZB_GET(c24_touch_until) || ZB_GET(c41_on)){
        ZB_SET(c23_gate,0);goto cancel;
    }
    c108.drained++;c108.delay=(unsigned)(now-c108.then);
    ZB_SET(c108_pending,0);
    c108_send(c108.strip,c108.kind,c108.tag,c108.flag,now);return 1;
expire:
    c108.expired++;ZB_SET(c108_pending,0);return 0;
cancel:
    c108.canceled++;ZB_SET(c108_pending,0);return 0;
}
static void c108_drain(void){
    if(!ZB_GET(c108_pending) || !zb_lock(&c78_lanes->lock))return;
    if(!c108_retry())ZB_SET(c78_lanes->lock,0);
}
static void c108_dump(void){
    say("manet-z108: cooldown=%u touch=%u live=%u whole=%u panel=%u other=%u collect=%u closed=%u failed=%u budget=%u phase=%u plan=%u waiting=%u direct=%u\n",
        c108.cooldown,c108.touch,c108.live,c108.whole,c108.panel,c108.other,c108.collect,
        c108.closed,c108.failed,c108.budget,c108.phase,c108.plan,c108.waiting,c108.direct);
    say("manet-z108q: saved=%u drained=%u expired=%u canceled=%u pending=%u retries=%u busy=%u unready=%u\n",
        c108.saved,c108.drained,c108.expired,c108.canceled,ZB_GET(c108_pending),c108.retries,c108.busy,c108.unready);
    say("manet-z108t: repeat=%u save=%u submit=%u check=%u use=%u delay=%u cost=%u\n",
        c108.repeat,c108.save,c108.submit,c108.check,c108.use,c108.delay,c108.cost);
}
