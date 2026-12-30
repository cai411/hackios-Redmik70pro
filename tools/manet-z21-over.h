/* Short CA spans: keep BGRA packed and broadcast alpha in registers.
 * The reference check and time gate cover every accepted size class.
 * Matches z16b_over for saturating arithmetic and exact aliasing. */
static inline void ca21_over(const uint8_t *top,const uint8_t *bottom,uint8_t *out,unsigned n){
    const uint8x16_t broadcast={3,3,3,3,7,7,7,7,11,11,11,11,15,15,15,15};
    while(n>=16){
        uint8x16x4_t t=vld1q_u8_x4(top);
        uint8x16_t any=vorrq_u8(vorrq_u8(t.val[0],t.val[1]),vorrq_u8(t.val[2],t.val[3]));
        uint8x16_t all=vandq_u8(vandq_u8(t.val[0],t.val[1]),vandq_u8(t.val[2],t.val[3]));
        if(!vmaxvq_u32(vreinterpretq_u32_u8(any))){
            if(out!=bottom)vst1q_u8_x4(out,vld1q_u8_x4(bottom));
        }else if(vminvq_u32(vreinterpretq_u32_u8(all))>=0xff000000u){
            if(out!=top)vst1q_u8_x4(out,t);
        }else{
            uint8x16x4_t b=vld1q_u8_x4(bottom);
            #pragma clang loop unroll(full)
            for(unsigned k=0;k<4;k++)
                t.val[k]=z16b_blend_bytes(t.val[k],b.val[k],vmvnq_u8(vqtbl1q_u8(t.val[k],broadcast)));
            vst1q_u8_x4(out,t);
        }
        n-=16;top+=64;bottom+=64;out+=64;
    }
    if(n)z16b_over(top,bottom,out,n);
}
