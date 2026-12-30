/* Validate sleep status and wake BUSY at their respective protocol phases.
 * Keep CM3 reset, GX off and all mappings pinned across this cycle. */
static bool c15a_guard(struct b5f_state *a,struct j5_power *q)
{
    if(!c15_retired || !c15_prepared || !a->reset || !q->configured ||
       !c53_bound || c9a_owned || !f5_active(a,1) || !j5_off(a) ||
       !f5_route(a,2) || !f5_image(a,0x27) || !c53_bank(a,0x27) ||
       a->bus[0] || a->g[0x163b0/4]!=15 || (a->g[0x16648/4]&0x80000e00u))return false;
    struct r5_tcs_sample t=r5_tcs_read(q->r);
    struct s5_config_sample s=s5_config_read(q->r,q->p);
    return t.valid==0x3ff && t.complete==0x3ff && s.valid==0x1ffff &&
        (s.match&0xffff)==0xffff && (s.raw[16]==0 || s.raw[16]==0x21);
}
static bool c15a_transition(struct b5f_state *a,struct j5_power *q,unsigned step)
{
    volatile uint32_t *req=a->g+0x26c1c/4;
    bool wake=step==2;
    unsigned before=q->r[4],prior=q->r[257],ack=req[1];
    hakios_say("manet-gpu: c15a begin=%u status=%#x busy=%#x ack=%#x\n",step,before,prior,ack);
    if(!c15a_guard(a,q) || *req || before==0xffffffffu || prior>1 || ack==0xffffffffu ||
       !!(before&65536)!=wake || (wake?(ack&2):prior))return false;
    f5_wr(req,wake?2:1);
    bool hit=wake?f5_poll(req+1,2,2,1000):f5_poll(q->r+4,65536,65536,1000);
    unsigned reply=req[1];
    bool settled=hit && (!wake || f5_poll(q->r+257,0xffffffffu,0,1000));
    if(!f5_active(a,1) || !j5_off(a) || *req!=(wake?2u:1u))return false;
    f5_wr(req,0);
    unsigned status=q->r[4],busy=q->r[257];
    bool valid=settled && !*req && reply!=0xffffffffu && status!=0xffffffffu &&
        !!(status&65536)!=wake && (wake?(!busy && (reply&2)):busy<=1) && c15a_guard(a,q);
    hakios_say("manet-gpu: c15a end=%u hit=%u reply=%#x req=%#x status=%#x busy=%#x valid=%u\n",
        step,(unsigned)hit,reply,*req,status,busy,(unsigned)valid);
    return valid;
}
static bool c15a_cycle(struct b5f_state *a,struct j5_power *q)
{
    for(unsigned step=1;step<=3;step++){
        if(!c15a_transition(a,q,step))return false;
        for(unsigned i=0;i<10;i++)f5_wait();
        if(!c15a_guard(a,q) || a->g[0x26c1c/4] ||
           (step==2 && q->r[257]) || !!(q->r[4]&65536)!=(step!=2))return false;
    }
    return true;
}
