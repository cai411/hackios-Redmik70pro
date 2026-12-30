// c23_gate protects the captured source and destination for the duration
// of this call. Never treat packed rows or a partial quad as a full image.
typedef uint32_t (*c70_call)(const uint32_t *,const uint32_t *,uint32_t *);
static c70_call c70_submit;
static uint32_t *c70_owned[3];
static unsigned c70_attempts,c70_done,c70_fallback,c70_last,c70_disabled;
int manet_c70_registration(uint32_t **p,c70_call fn){
    if(!p || !fn || c23_src || c70_submit)return 0;
    struct ca23_req test={(uintptr_t)p[0],(uintptr_t)p[1],(uintptr_t)p[2],
                          CA23_WIDTH,CA23_HEIGHT,CA23_PITCH,1,0,0};
    if(!ca23_valid(&test))return 0;
    memcpy(c70_owned,p,sizeof(c70_owned));
    c70_submit=fn;
    return 1;
}
static int c70_issue(struct ca23_req *r){
    if(!c70_submit || c70_disabled || c23_pending || !ca23_valid(r) ||
        r->width!=CA23_WIDTH || r->height!=CA23_HEIGHT || r->pitch!=CA23_PITCH ||
        r->front!=(uintptr_t)c70_owned[0] || r->back!=(uintptr_t)c70_owned[1] ||
        r->output!=(uintptr_t)c70_owned[2])return 0;
    c70_attempts++;
    unsigned f=c70_submit(c70_owned[0],c70_owned[1],c70_owned[2]);
    if(f<=0x5300u+c23_seq || f<=c70_last || f>0x5300u+CA23_LIMIT){
        c70_fallback++;c70_disabled=1;
        return 0;
    }
    c70_last=f;
    c70_done++;
    r->fence=f;
    r->seq=f-0x5300;
    return 1;
}
