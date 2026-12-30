/* A second foreground is optional. Both it and the inner foreground must
 * contribute at the same pixel over a nonempty background. No GPU addresses
 * are accepted from the render server. */
static inline unsigned ca21a_overlap(const struct ca21_live *p){
    unsigned shared=0;
    for(unsigned i=0;i<CA21_N;i++){
        uint32_t x=p->outer[i],a=x>>24,m=p->layers.top[i]>>24,b=p->layers.bottom[i]>>24;
        if((x&255)>a || ((x>>8)&255)>a || ((x>>16)&255)>a)return 0;
        shared+=a>0 && a<255 && m>0 && m<255 && b>0;
    }
    return shared;
}
