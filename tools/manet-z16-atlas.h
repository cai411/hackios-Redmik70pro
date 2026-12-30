/* The display producer and the board worker exchange only copied BGRA words.
 * A 46-pixel span maps to 80 panel columns. Eight spans and 16 guard words
 * per row fit the proven 384 x 56 A2D layout without changing its mapping. */
enum { Z16_SPAN=46, Z16_N=448, Z16_WORDS=384*56 };
struct z16_input {
    unsigned n;
    uint32_t now[Z16_WORDS], prior[Z16_WORDS];
};
static inline unsigned z16_at(unsigned i) { return (i/8)*384+(i%8)*46; }

/* A transparent hole retains the old layer. Changed pixels replace it.
 * Nonopaque incoming pixels are already resolved by CA. Use a transparent
 * backing for those, so they are not blended with stale desktop contents.
 * The leading span is resolved over a cleared base even for an idle swap. */
static inline unsigned z16_layers(const struct z16_input *in,uint32_t *front,uint32_t *back,
                                 unsigned *retained,unsigned *cleared)
{
    unsigned delta=0, keep=0, reset=0;
    __builtin_memset(front,0,Z16_WORDS*4);
    __builtin_memset(back,0,Z16_WORDS*4);
    for (unsigned j=0;j<in->n;j++) {
        unsigned at=z16_at(j);
        for (unsigned k=0;k<Z16_SPAN;k++) {
            unsigned i=at+k;
            uint32_t a=in->now[i], b=in->prior[i];
            delta+=a!=b;
            if (j && a==b) { back[i]=b; keep++; }
            else {
                front[i]=a;
                if (j && (a>>24)==255) back[i]=b;
                else reset++;
            }
        }
    }
    *retained=keep;
    *cleared=reset;
    return delta;
}
