/* SpringBoard owns this bounded log exclusively on its main queue. At
 * most one dispatch to the utility queue reads the sealed log. No
 * callback, context, CADisplayLink or caller pointer is retained here. */
enum { Z24_LINK_CAP = 16 };
struct z24_link_row {
    uint64_t start,down,tick,first,last,end,peak;
    unsigned n,range,warm,drag,downs,moves,ups;
};
struct z24_link_log {
    struct z24_link_row row[Z24_LINK_CAP];
    unsigned count,head,dropped,failures,no_link,armed,sealed,open;
};
static struct z24_link_log z24_log;

static void z24_record(uint64_t end){
    struct z24_link_log *log=&z24_log;
    if(log->sealed)return;
    unsigned i=(log->head+log->count)%Z24_LINK_CAP;
    if(log->count<Z24_LINK_CAP)log->count++;
    else{
        log->head=(log->head+1)%Z24_LINK_CAP;
        log->dropped++;
    }
    log->row[i]=(struct z24_link_row){
        z23_start,z23_down,z23_first_input,z23_first,z23_last,end,z23_peak,
        z23_ticks,z23_range,z23_actions[1],z23_actions[2],z23_actions[3],
        z23_actions[4],z23_actions[5]
    };
}
static void z24_emit(void *arg){
    const struct z24_link_log *log=arg;
    say("manet-z24w: report reason=%u listener_failures=%u no_link=%u kept=%u dropped=%u open=%u\n",
        log->sealed,log->failures,log->no_link,log->count,log->dropped,log->open);
    for(unsigned i=0;i<log->count;i++){
        const struct z24_link_row *r=&log->row[(log->head+i)%Z24_LINK_CAP];
        /* Keep each pair adjacent in one console write. The z23 analyzer
         * checks its timestamps against the original HID event window. */
        say("manet-z23w: link start=%llu down=%llu tick=%llu first=%llu last=%llu end=%llu n=%u peak=%llu range=%u\n"
            "manet-z23w: requests warm=%u drag=%u down=%u move=%u up=%u\n",
            (unsigned long long)r->start,(unsigned long long)r->down,
            (unsigned long long)r->tick,(unsigned long long)r->first,
            (unsigned long long)r->last,(unsigned long long)r->end,
            r->n,(unsigned long long)r->peak,r->range,
            r->warm,r->drag,r->downs,r->moves,r->ups);
    }
}
/* Both completion and watchdog run on the main queue. Neither affects
 * the actual link lifetime; incompletely observed windows stay unknown. */
static void z24_seal(unsigned reason){
    if(z24_log.sealed)return;
    z24_log.open=z23_link!=nil;
    z24_log.sealed=reason;
    dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_UTILITY,0),&z24_log,z24_emit);
}
static void z24_fallback(void *unused){
    (void)unused;
    z24_seal(2);
}
static void z24_arm(void){
    if(z24_log.sealed || z24_log.armed)return;
    z24_log.armed=1;
    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW,50000000000LL),
                     dispatch_get_main_queue(),NULL,z24_fallback);
}
static void z24_listen_finish(void){
    static int token;
    if(notify_register_dispatch("org.manet.finish24",&token,dispatch_get_main_queue(),
            ^(int t){(void)t;z24_seal(1);}))z24_log.failures|=32;
}
