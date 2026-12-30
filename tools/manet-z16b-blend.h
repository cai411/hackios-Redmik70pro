#ifndef MANET_Z16B_BLEND_H
#define MANET_Z16B_BLEND_H

#include <stdint.h>
#include <arm_neon.h>

/* One packed premultiplied BGRA row. dst may equal either input exactly.
 * For 0 <= p <= 65025, round(p/255) = (t + (t >> 8)) >> 8, t = p+128.
 * URSRA adds (p+128)>>8 to p, RSHRN supplies the other +128. */
static inline __attribute__((always_inline)) uint8x16_t
z16b_blend_bytes(uint8x16_t t, uint8x16_t b, uint8x16_t inv)
{
    uint16x8_t lo = vmull_u8(vget_low_u8(b), vget_low_u8(inv));
    uint16x8_t hi = vmull_high_u8(b, inv);
    lo = vrsraq_n_u16(lo, lo, 8);
    hi = vrsraq_n_u16(hi, hi, 8);
    return vqaddq_u8(t, vrshrn_high_n_u16(vrshrn_n_u16(lo, 8), hi, 8));
}

static void
z16b_over(const uint8_t *top, const uint8_t *bottom, uint8_t *dst, unsigned width)
{
    while (width >= 16) {
        uint8x16x4_t t = vld4q_u8(top);
        if (vminvq_u8(t.val[3]) == 255) {
            if (dst != top) vst4q_u8(dst, t);
        } else if (!vmaxvq_u8(vorrq_u8(vorrq_u8(t.val[0], t.val[1]),
                                       vorrq_u8(t.val[2], t.val[3])))) {
            /* Check all bytes so malformed alpha-zero pixels still saturate. */
            if (dst != bottom) vst1q_u8_x4(dst, vld1q_u8_x4(bottom));
        } else {
            uint8x16x4_t b = vld4q_u8(bottom);
            uint8x16_t inv = vmvnq_u8(t.val[3]);
            /* Constant lane indices avoid stack spills with the client's -Oz. */
            t.val[0] = z16b_blend_bytes(t.val[0], b.val[0], inv);
            t.val[1] = z16b_blend_bytes(t.val[1], b.val[1], inv);
            t.val[2] = z16b_blend_bytes(t.val[2], b.val[2], inv);
            t.val[3] = z16b_blend_bytes(t.val[3], b.val[3], inv);
            vst4q_u8(dst, t);
        }
        top += 64;
        bottom += 64;
        dst += 64;
        width -= 16;
    }
    while (width >= 4) {
        const uint8x16_t index = {3,3,3,3, 7,7,7,7, 11,11,11,11, 15,15,15,15};
        uint8x16_t t = vld1q_u8(top);
        uint8x16_t b = vld1q_u8(bottom);
        vst1q_u8(dst, z16b_blend_bytes(t, b, vmvnq_u8(vqtbl1q_u8(t, index))));
        top += 16;
        bottom += 16;
        dst += 16;
        width -= 4;
    }
    for (; width; --width) {
        unsigned inv = 255u - top[3];
        for (unsigned c = 0; c < 4; ++c) {
            unsigned p = bottom[c] * inv + 128u;
            unsigned v = top[c] + ((p + (p >> 8)) >> 8);
            dst[c] = (uint8_t)(v > 255u ? 255u : v);
        }
        top += 4;
        bottom += 4;
        dst += 4;
    }
}

#endif
