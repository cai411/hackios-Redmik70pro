// Warm queue measurement. Only the final scene is exposed to the client.
// Each sample includes CPU encoding, any ring wrap, and a distinct GPU fence.
static bool stream28(struct b5f_state *a,uint32_t *ring)
{
    unsigned pos=382,late=0,wraps=0;
    uint64_t start=c22_now(),last=start,peak=0;
    if(z20_scene_active.count!=3)return true;
    for(unsigned i=0;i<120;i++){
        struct z20_scene scene=z20_scene_active;
        if(i<119)scene.layers[1].x1=(uint16_t)(1+(i*7)%827);
        if(pos+182>8187){
            ring[pos]=c53_pkt(0x10,8191-pos);
            memset(ring+pos+1,0,(8191-pos)*4);
            ring[0]=c53_pkt(0x10,376);
            memset(ring+1,0,376*4);
            if(!c33_kick(a,ring,pos,377,0x6900+i) || !c33_wait(a,382,0x6900+i))return false;
            pos=382;wraps++;
        }
        if(z20_emit(ring+pos,177,&scene)!=177 ||
           !c33_kick(a,ring,pos,pos+177,0x6800+i) ||
           !c33_wait(a,pos+182,0x6800+i))return false;
        pos+=182;
        uint64_t now=c22_now(),delta=now-last;
        if(delta>peak)peak=delta;
        if(delta>16666666)late++;
        last=now;
    }
    // Restore the existing board self-test entry position with a retired NOP.
    ring[pos]=c53_pkt(0x10,8191-pos);
    memset(ring+pos+1,0,(8191-pos)*4);
    ring[0]=c53_pkt(0x10,376);
    memset(ring+1,0,376*4);
    if(!c33_kick(a,ring,pos,377,0x6a00) || !c33_wait(a,382,0x6a00))return false;
    hakios_say("manet-z28: offscreen=120 ns=%llu peak=%llu late=%u wraps=%u\n",
        (unsigned long long)(last-start),(unsigned long long)peak,late,wraps);
    return true;
}
