// Bounded, process-local observations. No synchronous logging in a render
// encoder and no retain of a client object, descriptor, or IOSurface.
namespace m68 {
using Count = std::atomic<uint32_t>;
enum Event { LIB, PSO, TEX, SURFACE, DIRECT, SHADOW, BUF, PASS, BUNDLE, DRAW,
             COMMIT, SUBMIT, ACCEPT, REJECT, NIL_TEX, ERROR, QUEUE, MAX };
static Count counts[MAX], slots, heads[8];
struct Note {
    Count ready;
    unsigned group, a, b, c;
    int rc;
    char kind[24], label[124];
};
static Note notes[64];
static unsigned inc(Event e) {
    return counts[e].fetch_add(1,std::memory_order_relaxed);
}
static unsigned get(Event e) { return counts[e].load(std::memory_order_relaxed); }
static void note(unsigned g,const char *kind,unsigned a,unsigned b,unsigned c,int rc,const char *label){
    static constexpr unsigned limit[8]={9,8,10,6,7,8,8,8};
    if(g>=8 || heads[g].fetch_add(1,std::memory_order_relaxed)>=limit[g])return;
    unsigned j=slots.fetch_add(1,std::memory_order_relaxed);
    if(j>=64)return;
    auto &n=notes[j];
    n.group=g; n.a=a; n.b=b; n.c=c; n.rc=rc;
    snprintf(n.kind,sizeof(n.kind),"%s",kind);
    unsigned i=0;
    for(;label && label[i] && i<sizeof(n.label)-1;i++){
        unsigned char v=label[i];
        n.label[i]=(v>=32 && v<=126)?v:' ';
    }
    n.label[i]=0;
    n.ready.store(1,std::memory_order_release);
}
static void issued(int rc, uint32_t seeds, const uint64_t *fence){
    inc(SUBMIT);
    inc(rc?REJECT:ACCEPT);
    note(6,"submit",seeds,rc||!fence?0:(unsigned)*fence,get(DRAW),rc,"");
}
}
extern "C" __attribute__((visibility("default"))) void manet_z68_report(
        void (*say)(const char *,...), unsigned step) {
    using namespace m68;
    if(!say || step>1)return;
    say("manet-z68: step=%u lib=%u pso=%u tex=%u ios=%u direct=%u shadow=%u buf=%u pass=%u bundle=%u draw=%u cb=%u submit=%u accept=%u reject=%u niltex=%u error=%u queue=%u\n",
        step,get(LIB),get(PSO),get(TEX),get(SURFACE),get(DIRECT),get(SHADOW),get(BUF),
        get(PASS),get(BUNDLE),get(DRAW),get(COMMIT),get(SUBMIT),get(ACCEPT),
        get(REJECT),get(NIL_TEX),get(ERROR),get(QUEUE));
    if(step!=1)return;
    for(unsigned i=0;i<64;i++){
        const auto &n=notes[i];
        if(!n.ready.load(std::memory_order_acquire))continue;
        say("manet-z68: i=%u kind=%s a=%u b=%u c=%u rc=%d %s\n",
            i,n.kind,n.a,n.b,n.c,n.rc,n.label);
    }
}
