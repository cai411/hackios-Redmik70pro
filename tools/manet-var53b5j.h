/* Gen7-9-1: one CM3 session, no HFI START, no CP or GX commands. */
struct j5_power {
    volatile uint32_t *r,*p;
    uint32_t old[16],gate,enable,start;
    bool configured;
};
static const unsigned j5_index[]={11,14,13,16,15,18,17,256,8,9,10,340,341,342,343,344};
static const uint32_t j5_data[]={1,0,0,0,0,0x80000021,0,0,0x4520,0x4510,0x4514,
    0xeaaae5a0,0xe1a1ebab,0xa2e0a581,0xecac82e2,0x0020edad};
static bool j5_off(struct b5f_state *a)
{
    uint32_t v=manet_stream_read(a->g+0x16340/4);
    return v!=0xffffffffu && (v&1);
}
static bool j5_handshake(struct b5f_state *a,struct j5_power *q,bool sleep)
{
    volatile uint32_t *req=a->g+0x26c1c/4;
    if(!q->configured || !f5_active(a,1) || !j5_off(a) || *req || q->r[257])return false;
    f5_wr(req,sleep?1:2);
    bool done=sleep?f5_poll(q->r+4,1u<<16,1u<<16,1000):
        f5_poll(req+1,2,2,1000);
    if(done)done=f5_poll(q->r+257,0xffffffff,0,1000);
    if(!f5_clock(a) || a->g[0x16000/4]!=1)return false;
    f5_wr(req,0);
    uint32_t status=q->r[4];
    hakios_say("manet-gpu: b5j sleep=%u status=%#x done=%u\n",(unsigned)sleep,status,(unsigned)done);
    return done && status!=0xffffffffu && !!(status&(1u<<16))==sleep &&
        !*req && f5_active(a,1) && j5_off(a);
}
static bool j5_prepare(struct b5f_state *a,struct j5_power *q)
{
#ifdef B53_HOST
    q->r=j5_r;q->p=j5_p;
#else
    q->r=(volatile uint32_t *)ml_io_map(0x3d50000,0x10000);
    q->p=(volatile uint32_t *)ml_io_map(0xb280000,0x10000);
#endif
    if(!q->r || !q->p || !f5_active(a,1) || !j5_off(a))return false;
    volatile uint32_t *r=q->r,*p=q->p;
    uint32_t status=r[4];
    q->gate=status&(1u<<24);
    q->enable=p[0x1140];q->start=p[0x1148];
    hakios_say("manet-gpu: b5j initial=%#x busy=%#x pdc=%#x start=%#x\n",status,r[257],q->enable,q->start);
    if(status==0xffffffffu || r[257] || a->g[0x26c1c/4] || q->start ||
       (q->enable && q->enable!=0x80000001))return false;
    for(unsigned i=0;i<16;i++){
        q->old[i]=manet_stream_read(r+j5_index[i]);
        if(q->old[i]==0xffffffffu)return false;
    }
    if(!f5_route(a,2) || !f5_image(a,0x27) || r[257])return false;
    if(q->enable){
        f5_wr(p+0x1140,0);
        if(p[0x1140])return false;
    }
    f5_wr(r+4,1u<<24);
    for(unsigned i=0;i<16;i++){
        if(r[257] || !f5_active(a,1))return false;
        f5_wr(r+j5_index[i],j5_data[i]);
        uint32_t got=manet_stream_read(r+j5_index[i]);
        if(got!=j5_data[i]){
            hakios_say("manet-gpu: b5j rsc_mismatch=%u got=%#x\n",i,got);
            if(got!=q->old[i])return false;
            while(i){
                unsigned k=--i;
                if(!f5_active(a,1) || r[257] || manet_stream_read(r+j5_index[k])!=j5_data[k])return false;
                f5_wr(r+j5_index[k],q->old[k]);
                if(manet_stream_read(r+j5_index[k])!=q->old[k])return false;
            }
            f5_wr(r+4,q->gate);
            f5_wr(p+0x1140,q->enable);
            return false;
        }
    }
    f5_wr(p+0x1148,0);
    f5_wr(p+0x1140,0x80000001);
    q->configured=p[0x1140]==0x80000001 && !p[0x1148] && !r[257];
    return q->configured && (!(status&(1u<<16)) || j5_handshake(a,q,false));
}
static bool j5_restore(struct b5f_state *a,struct j5_power *q)
{
    volatile uint32_t *r=q->r,*p=q->p;
    if(!q->configured || !f5_active(a,1) || !j5_off(a) || r[257] ||
        p[0x1140]!=0x80000001 || p[0x1148])return false;
    for(unsigned i=0;i<16;i++)
        if(manet_stream_read(r+j5_index[i])!=j5_data[i])return false;
    f5_wr(p+0x1140,0);
    if(p[0x1140])return false;
    for(unsigned i=16;i--;){
        if(r[257] || !f5_active(a,1))return false;
        f5_wr(r+j5_index[i],q->old[i]);
        if(manet_stream_read(r+j5_index[i])!=q->old[i])return false;
    }
    f5_wr(r+4,q->gate);
    f5_wr(p+0x1148,q->start);
    f5_wr(p+0x1140,q->enable);
    return p[0x1140]==q->enable && p[0x1148]==q->start && !r[257] &&
        (r[4]&(1u<<24))==q->gate;
}
static void j5_core(struct b5f_state *a)
{
    uint32_t sched[]={0,1,1,0},core[]={0,0,0xfafafafa,0xfafafafa};
    bool feature=j5_off(a) && i5_send(a,4,11,4,sched);
    bool ok=feature && j5_off(a) && i5_send(a,5,14,2,core);
    hakios_say("manet-gpu: b5j sched=%u core=%u cmd=%u/%u msg=%u/%u gx_off=%u\n",
        (unsigned)feature,(unsigned)ok,a->h[16],a->h[17],a->h[28],a->h[29],(unsigned)j5_off(a));
}
