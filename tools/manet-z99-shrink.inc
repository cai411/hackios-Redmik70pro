/* For the 828 -> 621 inner BGRA sampler, the exact Q16 position
 * of each group advances by 4 texels minus one Q16 unit. Over 207
 * groups none of the three taps crosses an integer texel boundary.
 * Per-group fractional parts start at 10922, 32767 and 54612, then
 * each decreases by one. Split at the two Q8 weight transitions.
 * A four-texel load maps to three results with no gather or overread. */
ZC_INLINE void c99_triplets(const uint8_t *a,const uint8_t *b,int16x8_t wy,
                          uint32_t *dst,unsigned start,unsigned stop,int x,int z){
    int16x8_t w01=vcombine_s16(vdup_n_s16(x*128),vdup_n_s16(127*128));
    int16x8_t w2=vdupq_n_s16(z*128);
    for(unsigned g=start;g<stop;g++){
        uint8x16_t t=vertical(a+16*g,b+16*g,wy);
        uint8x16_t r=vextq_u8(t,t,4);
        uint8x8_t lo=lerp8(vget_low_u8(t),vget_low_u8(r),w01);
        uint8x8_t hi=lerp8(vget_high_u8(t),vget_high_u8(r),w2);
        vst1_u8((uint8_t *)(dst+3*g),lo);
        vst1_lane_u32(dst+3*g+2,vreinterpret_u32_u8(hi),0);
    }
}
ZC_INLINE void c99_shrink(const uint8_t *a,const uint8_t *b,int16x8_t wy,uint32_t *dst){
    c99_triplets(a,b,wy,dst,0,85,42,213);
    c99_triplets(a,b,wy,dst,85,171,42,212);
    c99_triplets(a,b,wy,dst,171,207,41,212);
}
