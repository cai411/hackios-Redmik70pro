/* Boot attempt is terminal. Never return a possibly visible pool to XNU. */
static void f5_execute(struct b5f_state *a,struct b5_view *v)
{
    volatile uint32_t *g=a->g,*s=a->s,*c=a->cb,*bus=a->bus;
    uint64_t answer=0;
    a->phase=1;
    if(!b5d_safe(a->p,a->w,v) || !f5_clock(a) || !f5_route(a,0x20000) ||
       !b53_walk(manet_pool.mem) || bus[0]!=8 || bus[1]!=3 ||
       !a->root || a->root!=(kvtophys(manet_pool.mem[8])|(2ULL<<48)))return;
    hakios_say("manet-gpu: b5f publish root=private leaves=138 asid=2 reset=1\n");
    f5_wr(c,0);
    if(c[0] || !f5_clean(a) || g[0x16000/4]!=1)return;
    f5_root(c+8,a->root);
    if(b3_root((volatile const uint64_t *)(c+8))!=a->root ||
       !f5_clean(a) || g[0x16000/4]!=1 || c[0] || !f5_route(a,0x20000))return;
    f5_root(c+10,2ULL<<48);
    if(!f5_clean(a) || g[0x16000/4]!=1 || c[0] || !f5_route(a,0x20000))return;
    f5_wr(c+14,0xff44);
    f5_wr(c+15,0);
    f5_wr(c+1,0x32b);
    a->phase=2;
    hakios_say("manet-gpu: b5f roots match=%u control=%#x\n",(unsigned)f5_image(a,0),c[0]);
    if(!f5_sync(a) || !f5_image(a,0) || g[0x16000/4]!=1 || !f5_route(a,0x20000))return;
    f5_wr(c,0x27);
    a->phase=3;
    if(!f5_clean(a) || !f5_image(a,0x27) || g[0x16000/4]!=1 || !f5_route(a,0x20000))return;
    f5_wr(s+0xc14/4,2);
    if(!f5_active(a,1) || !f5_route(a,2) || !f5_image(a,0x27))return;
    a->phase=4;
    hakios_say("manet-gpu: b5f enabled=1 sid=5 bank=2 synced=1 scm_begin=1\n");
    int rc=hakios_scm_call(0x42002801,SCM_ONE_VALUE,9,0,0,&answer);
    hakios_say("manet-gpu: b5f scm=%d answer=%#x\n",rc,(unsigned)answer);
    if(rc || !f5_active(a,1) || !f5_image(a,0x27))return;
    a->phase=5;
    if(!f5_stage(a) || !f5_route(a,2) || !f5_image(a,0x27))return;
    a->phase=6;
    hakios_say("manet-gpu: b5f tcm=540 config=1 halt=%#x ack=%#x\n",bus[0],bus[1]);
    if(bus[0]!=8 || !f5_active(a,1))return;
    f5_wr(bus,0);
    if(bus[0] || !f5_poll(bus+1,3,0,500) || !f5_active(a,1) ||
       !f5_route(a,2) || !f5_image(a,0x27) || g[0x16070/4] || (g[0x16600/4]&1))return;
    a->phase=7;
    hakios_say("manet-gpu: b5f unhalt=1 ack=0 releasing=1\n");
    if(!f5_active(a,1) || bus[0] || (bus[1]&3))return;
    f5_wr(g+0x16000/4,0);
    for(unsigned i=0;i<5000 && f5_active(a,0);i++){
        uint32_t raw=g[0x16070/4];
        if((raw&0xfff)==0x100){a->fw=1;break;}
        if(raw&0xe00)break;
        f5_wait();
    }
    hakios_say("manet-gpu: b5f cm3_reset=%#x init=%#x ready=%u hfi_before=%#x\n",
        g[0x16000/4],g[0x16070/4],a->fw,g[0x16600/4]);
    if(a->fw && f5_active(a,0) && !(g[0x16600/4]&1) && !g[0x16618/4]){
        a->phase=8;
        f5_wr(g+0x16618/4,1);
        for(unsigned i=0;i<5000 && f5_active(a,0);i++){
            if(f5_live(a)){a->hfi=1;break;}
            f5_wait();
        }
        if(a->hfi){
            a->phase=9;
            a->ack=f5_query(a);
        }
    }
    /* Reassert reset even when the normal fault guard has tripped.
     * A foreign route or changed context forbids further control writes. */
    if(!f5_clock(a) || !f5_route(a,2) || !f5_image(a,0x27))return;
    f5_wr(g+0x16000/4,1);
    a->reset=f5_poll(g+0x16000/4,0xffffffffu,1,500);
    hakios_say("manet-gpu: b5f reset=%u hfi=%u ack=%u value=%#x status=%#x\n",
        a->reset,a->hfi,a->ack,a->value,g[0x16600/4]);
    if(!a->reset || bus[0] || (bus[1]&3) || !f5_clock(a))return;
    f5_wr(bus,1);
    if(bus[0]!=1 || !f5_poll(bus+1,3,1,500))return;
    f5_wr(bus,3);
    if(bus[0]!=3 || !f5_poll(bus+1,3,3,500))return;
    a->drained=1;
    if(!f5_route(a,2) || !f5_image(a,0x27) || g[0x16000/4]!=1)return;
    f5_wr(s+0xc14/4,0x20000);
    if(!f5_route(a,0x20000) || g[0x16000/4]!=1 || !f5_image(a,0x27))return;
    f5_wr(c,0);
    if(!f5_sync(a) || !f5_image(a,0) || !f5_route(a,0x20000) || g[0x16000/4]!=1)return;
    f5_root(c+8,0);
    if(b3_root((volatile const uint64_t *)(c+8)) || c[0] || !f5_clean(a) ||
       b3_root((volatile const uint64_t *)(c+10))!=(2ULL<<48) ||
       !f5_route(a,0x20000) || g[0x16000/4]!=1)return;
    f5_root(c+10,0);
    if(b3_root((volatile const uint64_t *)(c+10)) || !f5_route(a,0x20000) ||
       c[0] || g[0x16000/4]!=1 || !f5_clean(a))return;
    f5_wr(s+0x814/4,0);
    a->removed=!s[0x814/4] && s[0xc14/4]==0x20000 && !c[0] && !b3_root((volatile const uint64_t *)(c+8))
        && !b3_root((volatile const uint64_t *)(c+10)) && f5_clean(a);
}
static void f5_finish(struct b5f_state *a)
{
    hakios_say("manet-gpu: b5f end phase=%u fw=%u hfi=%u ack=%u reset=%u drain=%u removed=%u hold=1\n",
        a->phase,a->fw,a->hfi,a->ack,a->reset,a->drained,a->removed);
    hakios_say("manet-gpu: b5f state ctrl=%#x global=%#x cb=%#x irq=%u route=%#x halt=%#x ack=%#x cm3=%#x\n",
        a->cb[0],a->s[0x48/4],a->cb[0x58/4],a->w->latched,a->s[0xc14/4],
        a->bus[0],a->bus[1],a->g[0x16000/4]);
}
#ifndef B53_HOST
static bool b5f_boot(struct b53_ro *p,struct b3_watch *w,struct b5_view *parked)
{
    uint64_t freq;
    __asm__ volatile("mrs %0, cntfrq_el0":"=r"(freq));
    vm_offset_t q=manet_pool.mem[7];
    if(freq!=19200000 || manet_pool.visibility!=MANET_PRIVATE || manet_pool.count!=17 ||
       !b5d_safe(p,w,parked) || !manet_hfi_valid((volatile const uint32_t *)q) ||
       !b53_walk(manet_pool.mem) || !manet_flush_private(&manet_pool))return false;
    volatile uint32_t *page=(volatile uint32_t *)ml_io_map(0x3d0c000,0x4000);
    if(!page)return false;
    vm_offset_t alias=ml_io_map_unmappable(kvtophys(q),16384,VM_WIMG_WCOMB);
    if(!alias)return false;
    struct b5f_state a={.p=p,.w=w,.g=(volatile uint32_t *)p->gmu,
        .s=(volatile uint32_t *)p->global,.cb=(volatile uint32_t *)p->cb,
        .bus=page+0x3114/4,.h=(volatile uint32_t *)alias,
        .root=kvtophys(manet_pool.mem[8])|(2ULL<<48)};
    if(a.h[1]!=210 || a.h[4]!=17 || a.h[7]!=0x60020350 || a.h[19]!=0x60021350){
        ml_io_unmap(alias,16384);return false;
    }
    manet_pool.visibility=MANET_EXPOSED;
    f5_execute(&a,parked);
    manet_pool.visibility=MANET_HOLD;
    f5_finish(&a);
    panic("manet-gpu: b5f terminal return; retain clocks, queue alias and pool until reboot");
}
#endif
