/* Two bounded, immutable, premultiplied BGRA spans. Timestamps use the
 * same absolute timebase as the SwapBegin and SwapEnd counters. Neither
 * addresses nor GPU packet fields travel to the worker. */
#include "manet-z16b-row.h"
enum { ZD_MAX = 2, ZD_LIMIT = 128 };
struct zd_batch {
    uint64_t first,last;
    uint32_t tag,count,linear,reserved;
    struct zb_row rows[ZD_MAX];
};
struct zd_job {
    uint32_t tag,count,linear,src,sourceSid,seq,frame,sid,fence;
};
struct zd_reply {
    struct zd_job job;
    uint32_t mismatch;
    uint32_t pixels[ZD_MAX][ZB_N];
};
_Static_assert(sizeof(struct zd_batch)==6192 && sizeof(struct zd_reply)==2088,
               "fixed ioctl ABI");
_Static_assert(ZD_MAX*ZB_N<=16*56, "desktop slack");
static inline int zd_valid(const struct zd_batch *b)
{
    if (!b->tag || b->tag>ZD_LIMIT || !b->first || b->first>b->last ||
        !b->count || b->count>ZD_MAX || b->linear>1 || b->reserved ||
        (b->count==1 && (b->first!=b->last || b->linear))) return 0;
    for (unsigned i=0;i<b->count;i++)
        if (b->rows[i].tag!=b->tag || !zb_mixed(&b->rows[i])) return 0;
    return 1;
}
