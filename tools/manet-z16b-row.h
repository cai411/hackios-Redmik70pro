/* One contiguous premultiplied BGRA span. No addresses or packet fields.
 * The CPU reference is the actual vImage destination, not a model. */
enum { ZB_N = 256, ZB_LIMIT = 900 };
struct zb_row {
    uint32_t tag, width;
    uint32_t top[ZB_N], bottom[ZB_N], ref[ZB_N];
};
struct zb_reply {
    uint32_t tag, seq, mismatch;
    uint32_t pixels[ZB_N];
};
static inline unsigned zb_mixed(const struct zb_row *r)
{
    if (!r->tag || r->tag>ZB_LIMIT || r->width!=ZB_N) return 0;
    unsigned count=0;
    for (unsigned i=0;i<ZB_N;i++) {
        unsigned x=r->top[i], y=r->bottom[i], a=x>>24, b=y>>24;
        for (unsigned k=0;k<24;k+=8)
            if (((x>>k)&255)>a || ((y>>k)&255)>b) return 0;
        if (a && a<255 && b) count++;
    }
    return count;
}
