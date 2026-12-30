/* Swap counters are process-local. An independent time bucket is a
 * bounded content cache scope, never a frame or presentation receipt. */
static unsigned c26_begin,c26_error,c26_end,c26_layer,c26_nonzero,c26_sid;
static unsigned c26_inactive,c26_disabled,c26_group,c26_closed,c26_touch;
static unsigned c26_scope_rows,c26_scope_exact,c26_scope_pairs,c26_scope_jobs;
static unsigned c26_blends,c26_masked,c26_geometry,c26_matched,c26_hits;
static unsigned c26_down,c26_outside,c26_invalid;
#define C26_BUCKET 0x80000000u
static inline unsigned c26_scope(void){
    unsigned epoch=ZB_GET(c24_epoch);
    if(epoch)return epoch;
    unsigned g=ZB_GET(zc_group);
    if(!g || g>2 || !c23_window() || ZB_GET(c24_disabled) || ZB_GET(c24_fb))return 0;
    uint64_t now=c23_time();
    if(now<ZB_GET(c24_touch_until))return 0;
    return C26_BUCKET | (g<<28) | ((unsigned)(now/16667)&0xfffffffu);
}
static void c26_dump(void){
    say("manet-z26: begin=%u error=%u end=%u layer=%u higher=%u sid=%u inactive=%u disabled=%u group=%u closed=%u touch=%u\n",
        ZB_GET(c26_begin),ZB_GET(c26_error),ZB_GET(c26_end),ZB_GET(c26_layer),ZB_GET(c26_nonzero),
        ZB_GET(c26_sid),ZB_GET(c26_inactive),ZB_GET(c26_disabled),ZB_GET(c26_group),ZB_GET(c26_closed),ZB_GET(c26_touch));
    say("manet-z26: blends=%u masked=%u outside=%u matched=%u geometry=%u invalid=%u down=%u\n",
        ZB_GET(c26_blends),ZB_GET(c26_masked),ZB_GET(c26_outside),ZB_GET(c26_matched),ZB_GET(c26_geometry),ZB_GET(c26_invalid),ZB_GET(c26_down));
    say("manet-z26: bucket samples=%u exact=%u pairs=%u jobs=%u hits=%u\n",
        ZB_GET(c26_scope_rows),ZB_GET(c26_scope_exact),ZB_GET(c26_scope_pairs),ZB_GET(c26_scope_jobs),ZB_GET(c26_hits));
}
