/* A single expiring lease owned by the SpringBoard main queue. Timers
 * never hold an ObjC object or close a newer lease. Times in microseconds. */
enum { Z23_WARM=1, Z23_DRAG, Z23_DOWN, Z23_MOVE, Z23_UP };
struct z23_lease { uint64_t until; unsigned generation,active; };
static unsigned z23_renew(struct z23_lease *s,unsigned action,uint64_t now){
    uint64_t hold=0;
    switch(action){
    case Z23_WARM:case Z23_DRAG:
        if(s->active)return 0;
        hold=action==Z23_WARM?5500000:850000;
        break;
    case Z23_DOWN:case Z23_MOVE:
        s->active=1;hold=800000;
        break;
    case Z23_UP:
        if(!s->active)return 0;
        s->active=0;hold=180000;
        break;
    default:return 0;
    }
    if(!++s->generation)++s->generation;
    s->until=now+hold;
    return s->generation;
}
static int z23_due(const struct z23_lease *s,unsigned gen,uint64_t now){
    return s->until && gen==s->generation && now>=s->until;
}
