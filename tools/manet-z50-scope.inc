/* 24B119 dispatch_apply is synchronous. Publish immutable context for the
 * duration of the polygon. Threads read only the matching active slot.
 * No pixel pointer from another thread is ever dereferenced. */
struct c50_tag {
    uintptr_t owner,base;
    unsigned task,polygon,desktop,sid,serial;
};
struct c50_slot {uintptr_t state;struct c50_tag tag;};
static struct c50_slot c50_slots[256];
static _Thread_local struct c50_tag c50_current,c50_target;
static _Thread_local unsigned c50_worker;
static unsigned c50_gen,c50_published,c50_conflict,c50_blocks,c50_missed,c50_cross;
static unsigned c50_desk,c50_attributed,c50_direct,c50_pixels,c50_remote,c50_temp;
static struct c50_slot *c50_slot_for(uintptr_t state){
    return c50_slots+(((state>>4)^(state>>13)^(state>>21))&255);
}
static struct c50_slot *c50_bind(uintptr_t state,unsigned task,unsigned desktop,struct c50_tag t){
    if(!state || !task)return NULL;
    struct c50_slot *s=c50_slot_for(state);
    uintptr_t empty=0;
    if(!__atomic_compare_exchange_n(&s->state,&empty,1,0,__ATOMIC_ACQ_REL,__ATOMIC_RELAXED)){
        ZB_ADD(c50_conflict);return NULL;
    }
    if(!desktop)t=(struct c50_tag){0};
    t.owner=(uintptr_t)&c50_worker;t.task=task;t.polygon=ZB_ADD(c50_gen)+1;
    t.desktop=desktop;s->tag=t;
    ZB_SET(s->state,state);ZB_ADD(c50_published);return s;
}
static struct c50_tag c50_lookup(uintptr_t state){
    if(state>1){
        struct c50_slot *s=c50_slot_for(state);
        if(ZB_GET(s->state)==state)return s->tag;
    }
    return (struct c50_tag){0};
}
static void c50_hit(uintptr_t dst,unsigned n){
    struct c50_tag t=c50_current;
    if(!t.task)return;
    ZB_ADD(c50_attributed);
    if(t.owner!=(uintptr_t)&c50_worker)ZB_ADD(c50_remote);
    if(!t.desktop){ZB_ADD(c50_temp);return;}
    uintptr_t delta=dst-t.base;
    if(!t.base || !t.sid || !t.serial || delta>=3328*1792 ||
       (delta&3) || delta%3328+4*n>3312)return;
    ZB_ADD(c50_direct);
    __atomic_fetch_add(&c50_pixels,n,__ATOMIC_RELAXED);
}
