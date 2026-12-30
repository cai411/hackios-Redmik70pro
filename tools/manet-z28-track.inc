/* Last eight exact row snapshots on this worker. Numeric addresses are
 * labels only. Read pixels only through the current callback arguments. */
enum { C28_SLOTS=8 };
static _Thread_local struct c24_row c28_ring[C28_SLOTS],c28_temp[1];
static _Thread_local unsigned c28_pos;
static unsigned c28_front,c28_back,c28_both,c28_acc,c28_same,c28_changed,c28_matrix;
static unsigned c28_single_jobs,c28_single_hits,c28_single_pixels,c28_peak,c28_peak_area;
static unsigned c28_project,c28_outputs,c28_selected;
static _Thread_local struct {uintptr_t dst;unsigned n;} c28_last;
static inline struct c24_row *c28_find(const uint32_t *buf,unsigned n){
    for(unsigned i=0;i<C28_SLOTS;i++){
        struct c24_row *r=&c28_ring[(c28_pos-1-i)&(C28_SLOTS-1)];
        if(r->dst!=(uintptr_t)buf || !r->epoch)continue;
        if(r->n!=n)return NULL;
        if(memcmp(buf,r->data,4*n)){r->epoch=0;ZB_ADD(c28_changed);return NULL;}
        return r;
    }
    return NULL;
}
static void c28_save(const struct c24_row *from,const uint32_t *dst,unsigned depth){
    struct c24_row *r=&c28_ring[c28_pos++&(C28_SLOTS-1)];
    if(r!=from)memcpy(r,from,__builtin_offsetof(struct c24_row,data));
    r->depth=depth;r->dst=(uintptr_t)dst;
    memcpy(r->data,dst,4*r->n);
}
static void c28_log(void){
    say("manet-z28: fg=%u bg=%u both=%u acc=%u inplace=%u changed=%u matrix=%u proj=%u outputs=%u\n",
       ZB_GET(c28_front),ZB_GET(c28_back),ZB_GET(c28_both),ZB_GET(c28_acc),ZB_GET(c28_same),ZB_GET(c28_changed),
       ZB_GET(c28_matrix),ZB_GET(c28_project),ZB_GET(c28_outputs));
    say("manet-z28: anchored=%u submitted=%u hits=%u pixels=%u peak=%u area=%u\n",
       ZB_GET(c28_selected),ZB_GET(c28_single_jobs),ZB_GET(c28_single_hits),ZB_GET(c28_single_pixels),
       ZB_GET(c28_peak),ZB_GET(c28_peak_area));
}
