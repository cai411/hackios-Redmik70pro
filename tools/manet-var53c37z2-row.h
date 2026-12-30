/* One private, immutable 256-pixel CA A8 scanline. No user-provided GPU addresses. */
#ifndef MANET_Z2_ROW_H
#define MANET_Z2_ROW_H
#include <stdint.h>
#define MANET_Z2_MAGIC 0x5a325231u
#define Z2_W 230u
#define Z2_H 176u
#define Z2_N 256u

struct z2_row {
    uint8_t mask[Z2_W*Z2_H];
    uint32_t uv[Z2_N];       /* unsigned Q8 texel coordinates, x in low half */
    uint32_t native[Z2_N];   /* returned CA pixels, not our CPU model */
};
struct z2_desc {
    uint32_t magic, bytes;
    uint64_t row;
};
extern struct z2_row manet_z2_row;
extern unsigned manet_z2_state;

static inline int z2_valid(uint32_t uv)
{
    return (uv & 65535u) <= ((Z2_W-1)<<8) && (uv>>16) <= ((Z2_H-1)<<8);
}
/* CA rounds the vertical interpolation first, then horizontal. */
static inline unsigned z2_mix(unsigned a, unsigned b, unsigned t)
{
    return (a*(256-t)+b*t+128)>>8;
}
static inline uint32_t z2_model(const uint8_t *mask, uint32_t uv)
{
    unsigned x=(uv>>8)&255u, y=uv>>24;
    unsigned dx=x+1<Z2_W, dy=y+1<Z2_H ? Z2_W : 0;
    unsigned fy=(uv>>16)&255u;
    const uint8_t *p=mask+y*Z2_W+x;
    unsigned a=z2_mix(p[0],p[dy],fy), b=z2_mix(p[dx],p[dy+dx],fy);
    return 0x01010101u*z2_mix(a,b,uv&255u);
}
#endif
