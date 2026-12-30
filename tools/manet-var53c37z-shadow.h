/* var53c37z y2: offscreen GPU replay of one captured native A8 mask sample.
 * Private GPU memory only (src region 0x610a0000, dst slot 0x610d4000).
 * CPU reference pixels were produced from the same captured mask and are
 * copied in with the mask by the touch-device ioctl. */
#ifdef B53_HOST
static bool y2_run(struct b5f_state *a, uint32_t *ring, unsigned *head,
                   volatile uint32_t *src, volatile uint32_t **dst)
{
    (void)a; (void)ring; (void)head; (void)src; (void)dst;
    return true;
}
#else
static bool y2_run(struct b5f_state *a, uint32_t *ring, unsigned *head,
                   volatile uint32_t *src, volatile uint32_t **dst)
{
    unsigned state = __atomic_load_n(&manet_y2_state, __ATOMIC_ACQUIRE);
    if (state != 1) {
        hakios_say("manet-y2: skip state=%u\n", state);
        return true;
    }
    __atomic_store_n(&manet_y2_state, 2, __ATOMIC_RELEASE);
    const unsigned sw = MANET_Y2_W, sh = MANET_Y2_H, dw = MANET_Y2_OW, dh = MANET_Y2_OH;
    const unsigned src_words = sh * 256u, out_words = dw * dh;
    if (src_words > 49152u || out_words > 147456u || *head > 8190u - 77u) {
        __atomic_store_n(&manet_y2_state, 4, __ATOMIC_RELEASE);
        hakios_say("manet-y2: geometry error\n");
        return false;
    }
    /* A8 mask -> BGRA with each channel equal to the mask value; pitch 256 px
     * (4 bytes * 256 = 1024) preserves the native source row layout. */
    for (unsigned y = 0; y < sh; y++) {
        for (unsigned x = 0; x < 256u; x++) {
            uint32_t v = x < sw ? manet_y2_a8[y * sw + x] : 0u;
            src[y * 256u + x] = v | (v << 8) | (v << 16) | (v << 24);
        }
    }
    for (unsigned i = src_words; i < 49152u; i++)
        src[i] = 0xa5c30000u ^ i;
    volatile uint32_t *out = dst[0];
    for (unsigned i = 0; i < out_words; i++)
        out[i] = 0u;
    for (unsigned i = out_words; i < out_words + 4096u; i++)
        out[i] = 0xd2c30000u ^ i;
    c30_sync(src, 49152);
    c30_sync(out, out_words + 4096u);
    unsigned from = *head;
    uint32_t *p = ring + from;
    c29_cmd(p);
    p[14] = U_BLEND;
    p[31] = 0x610d4000u;
    p[34] = dw / 16u;
    p[44] = sw | (sh << 15);
    p[45] = 0x610a0000u;
    p[47] = (256u * 4u) << 3;
    p[50] = (sw - 1u) << 8;
    p[52] = (sh - 1u) << 8;
    p[56] = ((dh - 1u) << 16) | (dw - 1u);
    p[70] = p[13];
    p[71] = 0;
    uint64_t kick = c22_now();
    if (!c33_kick(a, ring, from, from + 72u, 0x3c01u) ||
        !c33_wait(a, from + 77u, 0x3c01u)) {
        __atomic_store_n(&manet_y2_state, 4, __ATOMIC_RELEASE);
        hakios_say("manet-y2: gpu failure\n");
        return false;
    }
    *head = from + 77u;
    uint64_t retired = c22_now();
    c30_sync(out, out_words + 4096u);
    unsigned diff = 0, bad = 0, maxerr = 0, guard = 0, first = 0, gpu_first = 0, cpu_first = 0;
    for (unsigned i = 0; i < out_words; i++) {
        uint32_t g = out[i], c = manet_y2_ref[i];
        if (g == c)
            continue;
        diff++;
        unsigned e = 0;
        for (unsigned s = 0; s < 32u; s += 8u) {
            unsigned l = (g >> s) & 255u, r = (c >> s) & 255u;
            unsigned d = l > r ? l - r : r - l;
            if (d > e)
                e = d;
        }
        if (e > maxerr)
            maxerr = e;
        if (e > 2u) {
            if (!bad) {
                first = i;
                gpu_first = g;
                cpu_first = c;
            }
            bad++;
        }
    }
    c30_sync(src, 49152);
    for (unsigned i = src_words; i < 49152u; i++)
        guard += src[i] != (0xa5c30000u ^ i);
    for (unsigned i = out_words; i < out_words + 4096u; i++)
        guard += out[i] != (0xd2c30000u ^ i);
    hakios_say("manet-y2: shadow w=%u h=%u src=%ux%u pixels=%u diff=%u bad=%u tol=2 max=%u guard=%u gpu_ns=%llu ref_ns=%u\n",
        dw, dh, sw, sh, out_words, diff, bad, maxerr, guard,
        (unsigned long long)(retired - kick), manet_y2_meta[4]);
    if (bad)
        hakios_say("manet-y2: first=%u cpu=%#x gpu=%#x\n", first, cpu_first, gpu_first);
    __atomic_store_n(&manet_y2_state, (guard || bad) ? 4u : 3u, __ATOMIC_RELEASE);
    return guard == 0;
}
#endif
