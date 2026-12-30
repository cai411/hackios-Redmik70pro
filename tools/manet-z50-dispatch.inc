extern void zc_ref15(const uint8_t *,unsigned long);
static void zc_draw15(const uint8_t *block,unsigned long index){
    uintptr_t state=c40_ptr(block+0x20);
    struct c50_tag t=c50_lookup(state),old=c50_current;
    unsigned prev=c40_task,token=c40_token;
    c50_current=t;
    c40_task=t.task;c40_token=t.desktop;
    if(!index){
        if(t.task){ZB_ADD(c50_blocks);if(t.desktop)ZB_ADD(c50_desk);}
        else if(c40_open())ZB_ADD(c50_missed);
    }
    if(t.task && t.owner!=(uintptr_t)&c50_worker)ZB_ADD(c50_cross);
    zc_ref15(block,index);
    c40_task=prev;c40_token=token;c50_current=old;
}
static void c50_polygon(const struct c40_vertex *v,unsigned n,const uint8_t *state){
    struct c50_tag old=c50_current;
    struct c50_slot *slot=c50_bind((uintptr_t)state,c40_task,c40_token,c50_target);
    c50_current=slot?slot->tag:(struct c50_tag){0};
    zc_ref10(v,n,state);
    if(slot)ZB_SET(slot->state,0);
    c50_current=old;
}
