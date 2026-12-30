/* Forward all declared 24B119 arguments unchanged. */
extern void zc_ref10(const struct c40_vertex *,unsigned,const uint8_t *);
extern void zc_ref11(void *,unsigned,unsigned,const unsigned short *,const void *,unsigned,unsigned,const void *);
extern void *zc_ref12(void *,unsigned,void *,unsigned,unsigned,unsigned,float,unsigned,float *,const char *);
extern void zc_ref13(void *,void *);
extern void zc_ref14(void *,void *);
static void zc_draw10(const struct c40_vertex *vertices,unsigned n,const uint8_t *state){
    unsigned old=c40_token;
    c40_token=c40_capture(vertices,n,state);
    zc_ref10(vertices,n,state);
    c40_token=old;
}
static void zc_draw11(void *ctx,unsigned mode,unsigned n,const unsigned short *indices,const void *vertices,
                      unsigned flags,unsigned count,const void *clip){
    unsigned old=c40_task;
    uintptr_t prev=c40_context;
    c40_context=(uintptr_t)ctx;c40_task=c40_open()?ZB_ADD(c40_tasks)+1:0;
    zc_ref11(ctx,mode,n,indices,vertices,flags,count,clip);
    c40_task=old;c40_context=prev;
}
static void *zc_draw12(void *ctx,unsigned slot,void *texture,unsigned flags,unsigned min,unsigned mag,float lod,
                       unsigned edge,float *out,const char *label){
    void *image=zc_ref12(ctx,slot,texture,flags,min,mag,lod,edge,out,label);
    if(image && c40_open())c40_bind((uintptr_t)ctx,(uintptr_t)image,(uintptr_t)texture);
    return image;
}
static void zc_draw13(void *ctx,void *image){
    if(ZB_GET(c40_bound))c40_release((uintptr_t)image);
    zc_ref13(ctx,image);
}
static void zc_draw14(void *ctx,void *surface){
    if(c40_open())ZB_ADD(c40_final);
    zc_ref14(ctx,surface);
}
