/* One bounded, linear BGRA surface transfer. Coordinates are Q8 texels.
 * The addresses are for copyin/out in the calling task only. */
#ifndef MANET_CA22_ABI
#define MANET_CA22_ABI
enum { CA22_WIDTH=828, CA22_PITCH=832, CA22_PIXELS=832*1792, CA22_LIMIT=96 };
struct ca22_req {
    uint64_t input,output;
    uint32_t width,height,pitch,rows,x0,x1,y0,y1,tag,seq,fence;
};
_Static_assert(sizeof(struct ca22_req)==64,"ca22 ABI");
static inline int ca22_valid(const struct ca22_req *r){
    if(!r || !r->input || !r->output || ((r->input|r->output)&3) ||
       !r->tag || r->tag>CA22_LIMIT || r->seq || r->fence ||
       !r->width || r->width>4096 || !r->height || r->height>4096 ||
       r->pitch!=((r->width+15u)&~15u) || r->pitch*r->height>CA22_PIXELS ||
       !r->rows || r->rows>CA22_PIXELS/CA22_PITCH ||
       r->x0>r->x1 || r->x1>((r->width-1)<<8) ||
       r->y0>r->y1 || r->y1>((r->height-1)<<8))return 0;
    uint64_t a=r->input+4u*r->pitch*r->height,b=r->output+4u*CA22_PITCH*r->rows;
    return a>r->input && b>r->output && (a<=r->output || b<=r->input);
}
#endif
