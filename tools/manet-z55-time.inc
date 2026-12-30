/* One in-flight request protected by c23_gate and the async completion
 * handshake. All times use the same microsecond clock as HID traces. */
static struct c55_time {
    uint64_t prepare,queued,start;
    unsigned group,w,h,elapsed;
} c55_time[CA23_LIMIT];
static void c55_prepare(unsigned i,unsigned group){
    c55_time[i]=(struct c55_time){.prepare=c23_time(),.group=group+1,
        .w=c23_request.width,.h=c23_request.height};
}
static void c55_queue(void){
    if(c23_sent && c23_sent<=CA23_LIMIT)c55_time[c23_sent-1].queued=c23_time();
}
static void c55_done(const struct ca23_req *r,uint64_t start,unsigned us){
    (void)r;
    if(c23_sent && c23_sent<=CA23_LIMIT){
        c55_time[c23_sent-1].start=start;c55_time[c23_sent-1].elapsed=us;
    }
}
static void c55_times(void){
    for(unsigned i=0;i<c23_sent && i<CA23_LIMIT;i++){
        struct c55_time a=c55_time[i];
        say("manet-z55: job=%u g=%u w=%u h=%u prep=%llu queue=%llu start=%llu us=%u\n",
            i+1,a.group,a.w,a.h,(unsigned long long)a.prepare,(unsigned long long)a.queued,
            (unsigned long long)a.start,a.elapsed);
    }
}
