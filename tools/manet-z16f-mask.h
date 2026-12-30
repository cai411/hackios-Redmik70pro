/* Value key, no addresses. Unused fields are zero. */
struct zf_mask {
    float p[2],step[2],bounds[4],shape[11];
    uint32_t mode;
};
_Static_assert(sizeof(struct zf_mask)==80,"mask key layout");
