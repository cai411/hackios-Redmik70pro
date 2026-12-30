/* Each bit means that a callback overlapped a 1ms cell. Nested callbacks
 * are not additive. No per-callback allocation, log IO or lock. */
static unsigned c56_phase;
static uint64_t c56_base[4],c56_grid[4][5][16];
static void c56_arm(unsigned down){
    uint64_t lead=ZB_GET(c24_touch_until);
    if(!down || down>4 || lead<=16667)return;
    ZB_SET(c56_base[down-1],lead-16667);
    ZB_SET(c56_phase,down);
}
static inline uint64_t c56_start(void){
    unsigned p=ZB_GET(c56_phase);
    if(!p)return 0;
    uint64_t now=c23_time();
    return now-ZB_GET(c56_base[p-1])<1024000?now:0;
}
static void c56_range(unsigned k,uint64_t start,uint64_t end){
    unsigned p=ZB_GET(c56_phase);
    if(!p || !start || end<start || k>3)return;
    uint64_t base=ZB_GET(c56_base[p-1]);
    if(start-base>=1024000)return;
    unsigned l=(start-base)/1000,r=end-base>=1024000?1023:(end-base)/1000;
    if(!k)__atomic_fetch_or(&c56_grid[p-1][4][l/64],1ULL<<(l%64),__ATOMIC_RELAXED);
    while(l<=r){
        unsigned last=(l|63)<r?(l|63):r;
        uint64_t mask=(~0ULL<<(l%64))&(~0ULL>>(63-last%64));
        __atomic_fetch_or(&c56_grid[p-1][k][l/64],mask,__ATOMIC_RELAXED);
        l=last+1;
    }
}
static inline void c56_mark(unsigned k,uint64_t start){
    if(start)c56_range(k,start,c23_time());
}
static void c56_dump(void){
    static const char hex[]="0123456789abcdef";
    for(unsigned p=0;p<4;p++)for(unsigned k=0;k<5;k++){
        char buf[257];
        for(unsigned i=0;i<16;i++){
            uint64_t v=ZB_GET(c56_grid[p][k][i]);
            for(unsigned j=0;j<16;j++)buf[16*i+j]=hex[(v>>(4*j))&15];
        }
        buf[256]=0;
        say("manet-z56: p=%u k=%u base=%llu bits=%s\n",2*p+2,k,(unsigned long long)ZB_GET(c56_base[p]),buf);
    }
}
