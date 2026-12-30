/* Kernel-only contract. Source pointers are consumed synchronously by the
 * presenter and never placed in a device packet or retained by the worker. */
enum { D30_W=828,D30_H=1792,D30_P=832,D30_X=1440,D30_Y=3200,D30_MAX=4 };
struct d30_rect {
    unsigned w,h,x,y,right,bottom; /* destination half open */
};
struct d30_input {
    struct d30_rect rect;
    const uint8_t *pixels;
    unsigned stride,sid;
};
struct d30_reply {
    unsigned seq,fence,stage,gpu,latency,pixels,commands,checks,maxerr,failed;
    unsigned write_us,samples,mismatch,hash;
};
#ifdef __cplusplus
extern "C" {
#endif
unsigned manet_d30(const struct d30_input *,unsigned,unsigned,uint64_t,uint64_t,
                   volatile uint64_t *,struct d30_reply *);
#ifdef __cplusplus
}
#endif
