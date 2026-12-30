/* Premultiplied BGRA front over back. Pitch is in pixels for all three
 * buffers. User pointers only identify bounded copies for this call. */
#ifndef MANET_CA23_ABI
#define MANET_CA23_ABI
enum { CA23_WIDTH=828,CA23_HEIGHT=1792,CA23_PITCH=832,CA23_LIMIT=96 };
struct ca23_req {
    uint64_t front,back,output;
    uint32_t width,height,pitch,tag,seq,fence;
};
_Static_assert(sizeof(struct ca23_req)==48,"ca23 ABI");
static inline int ca23_valid(const struct ca23_req *r){
    if(!r || !r->front || !r->back || !r->output || ((r->front|r->back|r->output)&3) ||
       !r->tag || r->tag>CA23_LIMIT || r->seq || r->fence ||
       !r->width || r->width>CA23_WIDTH || !r->height || r->height>CA23_HEIGHT ||
       r->pitch!=((r->width+15u)&~15u))return 0;
    uint64_t bytes=4u*r->pitch*r->height;
    uint64_t a=r->front+bytes,b=r->back+bytes,c=r->output+bytes;
    return a>r->front && b>r->back && c>r->output &&
           (a<=r->back || b<=r->front) && (a<=r->output || c<=r->front) &&
           (b<=r->output || c<=r->back);
}
#endif
