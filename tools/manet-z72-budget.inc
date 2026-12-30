/* c23_gate serializes admission. A cached prediction cannot claim a reservation. */
enum { C72_RESERVE=4, C72_LOCAL=2 };
static unsigned c72_full,c72_local,c72_slow,c72_local_us,c72_current;
static unsigned c72_checked,c72_used,c72_mixed,c72_equal,c72_whole,c72_peak;
static unsigned c72_skip[18],c72_pre[16],c72_candidate,c72_rect,c72_on;
static int c72_allowed(unsigned full){
    if(c23_sent>=CA23_LIMIT || c23_failed>=2)return 0;
    if(full)return c72_full<C72_RESERVE && c72_slow<2;
    return c23_slow<2 && c23_sent-c72_full<CA23_LIMIT-C72_RESERVE;
}
static void c72_dump(void){
    say("manet-z72: candidates=%u rect=%u local=%u issued=%u checked=%u mixed=%u used=%u whole=%u equal=%u peak_us=%u slow=%u\n",
        c72_candidate,c72_rect,c72_local,c72_full,c72_checked,c72_mixed,c72_used,c72_whole,c72_equal,c72_peak,c72_slow);
    for(unsigned i=0;i<16;i++)if(c72_pre[i])say("manet-z72: input=%u n=%u\n",i,c72_pre[i]);
    for(unsigned i=0;i<18;i++)if(c72_skip[i])say("manet-z72: gate=%u n=%u\n",i,c72_skip[i]);
}
