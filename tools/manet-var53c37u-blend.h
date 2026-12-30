/* A750 A2D source-over on private, retired c33 surfaces. Pixel bytes B,G,R,A.
 * RGB and alpha both use ONE, ONE_MINUS_SRC_ALPHA and ADD. */
enum {
    U_SRC_WIDTH = 828, U_SRC_HEIGHT = 56, U_SRC_PITCH = 832,
    U_DST_PITCH = 1440, U_DST_WORDS = 147456,
    U_BLEND = 1u | (1u << 6) | (7u << 14) | (1u << 19) | (7u << 27)
};

static uint32_t u_opacity(uint32_t pixel, unsigned alpha)
{
    uint32_t out = 0;
    for (unsigned shift = 0; shift < 32; shift += 8) {
        unsigned channel = (pixel >> shift) & 255;
        out |= ((channel * alpha + 127) / 255) << shift;
    }
    return out;
}

static uint32_t u_background(unsigned x, unsigned y)
{
    uint32_t color = 0xff000000u | ((x * 13 + y) & 255) |
        (((y * 7 + 31) & 255) << 8) | (((x + y * 3 + 61) & 255) << 16);
    return u_opacity(color, (x / 5 + 23 * y + 71) & 255);
}

static uint32_t u_over(uint32_t fg, uint32_t bg)
{
    uint32_t attenuated = u_opacity(bg, 255 - (fg >> 24));
    uint32_t out = 0;
    for (unsigned shift = 0; shift < 32; shift += 8) {
        unsigned sum = ((fg >> shift) & 255) + ((attenuated >> shift) & 255);
        out |= (sum > 255 ? 255u : sum) << shift;
    }
    return out;
}

/* Pixel centers, clamp to edge, Q16 coordinates. Keep full precision
 * through both bilinear axes before rounding to UNORM8. */
static unsigned u_axis(unsigned i, unsigned input, unsigned output)
{
    unsigned center = (unsigned)(((uint64_t)(2 * i + 1) * input << 15) / output);
    unsigned last = (input - 1) << 16;
    if (center <= 32768) return 0;
    return center - 32768 > last ? last : center - 32768;
}

static uint32_t u_sample(const uint32_t *src, unsigned u, unsigned v)
{
    unsigned x = u >> 16, y = v >> 16;
    unsigned dx = x + 1 < U_SRC_WIDTH, dy = y + 1 < U_SRC_HEIGHT ? U_SRC_PITCH : 0;
    const uint32_t *p = src + y * U_SRC_PITCH + x;
    unsigned wx = u & 65535, wy = v & 65535;
    uint32_t out = 0;
    for (unsigned shift = 0; shift < 32; shift += 8) {
        uint64_t a = ((p[0] >> shift) & 255) * (65536 - wx) + ((p[dx] >> shift) & 255) * wx;
        uint64_t b = ((p[dy] >> shift) & 255) * (65536 - wx) + ((p[dy+dx] >> shift) & 255) * wx;
        out |= (uint32_t)((a * (65536 - wy) + b * wy + 0x80000000ULL) >> 32) << shift;
    }
    return out;
}

static bool u_run(struct b5f_state *a, uint32_t *ring, unsigned *head,
                  volatile uint32_t *src, volatile uint32_t *dst, unsigned live)
{
    static uint32_t shadow[U_SRC_HEIGHT * U_SRC_PITCH];
    static unsigned axis[U_DST_PITCH];
    bool passed = true;
    /* First consume the last real tile still in the retired source.
     * Apply a test opacity ramp to this already premultiplied layer. */
    for (unsigned mode = live ? 0 : 1; mode <= 2; mode++) {
        unsigned width = mode == 1 ? U_SRC_WIDTH : U_DST_PITCH;
        unsigned height = mode == 1 ? U_SRC_HEIGHT : 100;
        unsigned from = *head, fence = 0x3700 + mode;
        if (from > 8190 - 77) return false;
        for (unsigned y = 0; y < U_SRC_HEIGHT; y++) {
            for (unsigned x = 0; x < U_SRC_PITCH; x++) {
                unsigned i = y * U_SRC_PITCH + x;
                uint32_t raw = mode ? c29_pattern(x,y) : src[i];
                shadow[i] = x < U_SRC_WIDTH ? u_opacity(raw, (x + y * 19) & 255) : 0xa5000000u + i;
                src[i] = shadow[i];
            }
        }
        for (unsigned x = 0; x < width; x++) axis[x] = u_axis(x, U_SRC_WIDTH, width);
        for (unsigned i = 0; i < U_DST_WORDS; i++) {
            unsigned x = i % U_DST_PITCH, y = i / U_DST_PITCH;
            dst[i] = x < width && y < height ? u_background(x,y) : 0xd3000000u + i;
        }
        c30_sync(src,49152);
        c30_sync(dst,U_DST_WORDS);
        uint32_t *p = ring + from;
        c29_cmd(p);
        if (p[13] != c28_reg(0x8c01,1) || p[14] || p[31] != 0x610d4000u) return false;
        p[14] = U_BLEND;
        p[56] = ((height - 1) << 16) | (width - 1);
        p[70] = p[13];
        p[71] = 0;
        uint64_t start = c22_now();
        if (!c33_kick(a,ring,from,from+72,fence) || !c33_wait(a,from+77,fence)) return false;
        *head = from + 77;
        uint64_t retired = c22_now();
        c30_sync(src,49152);
        c30_sync(dst,U_DST_WORDS);
        unsigned guard = 0, diff = 0, bad = 0, peak = 0, edges = 0, endpoints = 0;
        unsigned first = ~0u, observed = 0, expected = 0;
        for (unsigned i = 0; i < 49152; i++)
            guard += src[i] != (i < U_SRC_HEIGHT * U_SRC_PITCH ? shadow[i] : 0xc3000000u + i);
        for (unsigned i = 0; i < U_DST_WORDS; i++) {
            unsigned x = i % U_DST_PITCH, y = i / U_DST_PITCH;
            if (x >= width || y >= height) {
                guard += dst[i] != 0xd3000000u + i;
                continue;
            }
            unsigned v = u_axis(y,U_SRC_HEIGHT,height);
            uint32_t fg = u_sample(shadow,axis[x],v);
            uint32_t cpu = u_over(fg,u_background(x,y)), gpu = dst[i];
            if (cpu == gpu) continue;
            diff++;
            unsigned error = 0;
            for (unsigned shift = 0; shift < 32; shift += 8) {
                unsigned l = (cpu >> shift) & 255, r = (gpu >> shift) & 255;
                unsigned delta = l > r ? l - r : r - l;
                if (delta > error) error = delta;
            }
            if (error > peak) peak = error;
            if (mode == 1 && ((fg >> 24) == 0 || (fg >> 24) == 255)) endpoints++;
            if (error > (mode == 1 ? 1u : 2u)) {
                if (!bad) { first = i; observed = gpu; expected = cpu; }
                bad++;
                if (!x || !y || x+1 == width || y+1 == height) edges++;
            }
        }
        hakios_say("manet-gpu: blendU mode=%u live=%u pixels=%u diff=%u bad=%u max=%u edges=%u endpoints=%u guard=%u fence=%u gpu_ns=%llu cpu_ns=%llu\n",
            mode,live,width*height,diff,bad,peak,edges,endpoints,guard,fence,
            (unsigned long long)(retired-start),(unsigned long long)(c22_now()-retired));
        if (bad) hakios_say("manet-gpu: blendU first=%u cpu=%#x gpu=%#x\n",first,expected,observed);
        if (guard) return false;
        if (bad || endpoints) passed = false;
    }
    hakios_say("manet-gpu: blendU pass=%u\n",(unsigned)(passed && live));
#ifdef B53_HOST
    assert(passed && live);
#endif
    /* Pixel mismatches stay private. Complete the normal ring reset and detach. */
    return true;
}
