/* Short trace bursts track worker-local intermediates even before a
 * display mapping is discovered. Never infer resource ownership from bytes. */
static _Thread_local unsigned c37_tick,c37_left,c37_probe;
static unsigned c37_seen,c37_fg,c37_bg,c37_chain,c37_both,c37_distinct,c37_nested;
static unsigned c37_to_target,c37_blend_target,c37_solid,c37_opaque,c37_alpha,c37_clear;
static unsigned c37_tex,c37_half,c37_mask,c37_w,c37_h,c37_large;
static int c37_start(unsigned n){
    if(!n || n>828 || !c23_window() || ZB_GET(zc_group)>2)return 0;
    if(!(c37_tick++&1023))c37_left=32;
    return c37_left!=0;
}
static void c37_before(const uint32_t *fg,const uint32_t *bg,unsigned n){
    struct c36_record *f=c36_find(fg,n),*b=c36_find(bg,n);
    ZB_ADD(c37_seen);
    if(f){
        ZB_ADD(c37_fg);
        if(f->kind==6)ZB_ADD(c37_chain);
        else if(f->kind==7)ZB_ADD(c37_half);
        else if(f->kind<=2)ZB_ADD(c37_tex);
        else if(f->kind!=5)ZB_ADD(c37_mask);
        if(f->w && f->h){ZB_SET(c37_w,f->w);ZB_SET(c37_h,f->h);}
        if(f->w>=512 && f->h>=512)ZB_ADD(c37_large);
    }
    if(b)ZB_ADD(c37_bg);
    if(f && b){
        ZB_ADD(c37_both);
        if(f->base && b->base && f->base!=b->base)ZB_ADD(c37_distinct);
        if(f->kind==6 || b->kind==6)ZB_ADD(c37_nested);
    }
}
static void c37_target(const uint32_t *fg,unsigned n){
    struct c36_record *p=c36_find(fg,n);
    if(p){
        ZB_ADD(c37_to_target);if(p->kind==6)ZB_ADD(c37_blend_target);
    }
    unsigned solid=1,opaque=1,clear=1;
    for(unsigned i=0;i<n;i++){
        unsigned v=fg[i];
        solid&=v==fg[0];opaque&=(v>>24)==255;clear&=(v>>24)==0;
    }
    if(solid)ZB_ADD(c37_solid);
    if(clear)ZB_ADD(c37_clear);
    else if(opaque)ZB_ADD(c37_opaque);
    else ZB_ADD(c37_alpha);
}
static void c37_dump(void){
    say("manet-z37: seen=%u fg=%u bg=%u chain=%u both=%u distinct=%u nested=%u tex=%u half=%u mask=%u large=%u w=%u h=%u\n",
        ZB_GET(c37_seen),ZB_GET(c37_fg),ZB_GET(c37_bg),ZB_GET(c37_chain),ZB_GET(c37_both),
        ZB_GET(c37_distinct),ZB_GET(c37_nested),ZB_GET(c37_tex),ZB_GET(c37_half),ZB_GET(c37_mask),
        ZB_GET(c37_large),ZB_GET(c37_w),ZB_GET(c37_h));
    say("manet-z37: matched=%u blended=%u solid=%u opaque=%u clear=%u other=%u\n",
        ZB_GET(c37_to_target),ZB_GET(c37_blend_target),ZB_GET(c37_solid),ZB_GET(c37_opaque),ZB_GET(c37_clear),ZB_GET(c37_alpha));
}
