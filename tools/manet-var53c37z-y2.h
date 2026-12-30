/* var53c37z y2: user-staged A8 mask sample + kernel GPU shadow replay. */
#ifndef _MANET_Y2_H
#define _MANET_Y2_H
#include <stdint.h>
#define MANET_Y2_MAGIC 0x59324732u
#define MANET_Y2_W 230
#define MANET_Y2_H 176
#define MANET_Y2_OW 256
#define MANET_Y2_OH 192
#define MANET_Y2_SRC_N (MANET_Y2_W * MANET_Y2_H)
#define MANET_Y2_OUT_N (MANET_Y2_OW * MANET_Y2_OH)
struct manet_y2_desc {
    uint32_t magic, w, h, ow, oh;
    uint32_t flags, cpu_ns, resv;
    uint64_t src, ref, stamp;
};
extern uint8_t manet_y2_a8[MANET_Y2_SRC_N];
extern uint32_t manet_y2_ref[MANET_Y2_OUT_N];
extern volatile unsigned manet_y2_state;
extern unsigned manet_y2_meta[8];
#endif
