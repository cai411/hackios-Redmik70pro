/* Fixed premultiplied BGRA planes. The render server supplies pixels only.
 * Source-over is the only operation. No handles, addresses, or GPU words. */
enum { CA21_N=256, CA21_TILE=3, CA21_TILES=26, CA21_LIMIT=256, CA21_DIRECT=96 };
struct ca21_planes { uint32_t top[CA21_N],bottom[CA21_N]; };
struct ca21_live {
    uint32_t tag,seq,fence,phase;
    struct ca21_planes layers;
    uint32_t output[CA21_N];
};
struct ca21_pack {
    uint32_t tag,index;
    struct ca21_planes planes[CA21_TILE];
};
struct ca21_out {
    uint32_t tag,index,seq,fence,frame,sid;
    uint32_t output[CA21_TILE*2][CA21_N];
};
_Static_assert(sizeof(struct ca21_live)==3088 && sizeof(struct ca21_pack)==6152 &&
    sizeof(struct ca21_out)==6168, "ca21 bounded ABI");
static inline unsigned ca21_valid(const struct ca21_planes *pair){
    unsigned used=0;
    for(unsigned i=0;i<CA21_N;i++){
        unsigned t=pair->top[i],b=pair->bottom[i],a=t>>24;
        if(!a && t)return 0;
        for(unsigned j=0;j<24;j+=8)
            if(((t>>j)&255)>a || ((b>>j)&255)>(b>>24))return 0;
        used+=a>0 && a<255 && (b>>24)>0;
    }
    return used;
}
