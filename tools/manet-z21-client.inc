/* The only source of either plane is the live CA source-over call.
 * A direct reply replaces the destination in that same call. Deferred
 * replies may serve later calls only after comparing BOTH complete inputs.
 * The old service keeps its own independent counters and verifier. */
#include "manet-z21-planes.h"
enum { CA21_ROWS=CA21_TILE*CA21_TILES, CA21_CACHE=1024 };
struct ca21_line {
    unsigned lock,key;
    struct ca21_planes pair;
    uint32_t result[CA21_N];
};
static struct ca21_line ca21_lines[CA21_CACHE];
struct ca21_event { unsigned tag,seq,fence,phase,mixed,used,err; uint64_t first,last; };
struct ca21_batchlog { unsigned seq,frame,sid,mixed; };
static struct ca21_event ca21_events[CA21_DIRECT];
static struct ca21_batchlog ca21_batches[CA21_LIMIT];
static unsigned ca21_lock,ca21_tried,ca21_used,ca21_hits,ca21_bad,ca21_ready;
static uint64_t ca21_next;
/* Collector owns state 1; poller owns states 2 and 3. */
static unsigned ca21_state,ca21_count,ca21_banks,ca21_tx,ca21_rx,ca21_fail,ca21_sampled;
static struct ca21_pack ca21_packets[CA21_TILES];
static struct ca21_out ca21_answers[CA21_TILES/2];
static uint32_t ca21_ref[CA21_ROWS][CA21_N];
static unsigned ca21_keys[CA21_ROWS];
static inline unsigned ca21_hash(const void *a,const void *b){
    unsigned s,t;
    memcpy(&s,(const char *)a+340,4);
    memcpy(&t,(const char *)b+676,4);
    unsigned h=zb_key(a,b)^(s*0x9e3779b1u)^(t*0x85ebca77u);
    h=(h^(h>>16))*0x7feb352du;
    return (h^(h>>15))|1u;
}
static __attribute__((noinline)) bool ca21_now(const void *a,const void *b,void *dst,unsigned quota){
    if(!zb_lock(&ca21_lock))return false;
    bool used=false;
    uint64_t t=micros(mach_absolute_time());
    if(t>=ca21_next && ca21_tried<quota && ca21_tried<CA21_DIRECT && !ZB_GET(zf_deadline)){
        struct ca21_live live={0};
        memcpy(live.layers.top,a,1024);memcpy(live.layers.bottom,b,1024);
        unsigned mixed=ca21_valid(&live.layers);
        if(mixed){
            uint32_t ref[CA21_N];
            struct ca21_event *e=ca21_events+ca21_tried;
            live.tag=e->tag=ca21_tried+1;
            e->mixed=mixed;e->first=t;
            ca21_next=t+80000;
            ZB_ADD(ca21_tried);
            if(!ioctl(zd_fd,_IOWR('H',46,struct ca21_live),&live)){
                e->seq=live.seq;e->fence=live.fence;e->phase=live.phase;
                zf_over(a,b,(void *)ref,CA21_N);
                if(live.tag==e->tag && live.phase>=2 && live.phase<=9 && live.seq &&
                   live.seq<=CA21_DIRECT && live.fence==0x5100u+live.seq &&
                   !memcmp(live.layers.top,a,1024) && !memcmp(live.layers.bottom,b,1024) &&
                   !memcmp(live.output,ref,1024)){
                    memcpy(dst,live.output,1024);
                    used=true;e->used=1;ca21_used++;
                }else ZB_ADD(ca21_bad);
            }else e->err=errno;
            e->last=micros(mach_absolute_time());
        }
    }
    ZB_SET(ca21_lock,0);
    return used;
}
static __attribute__((noinline)) void ca21_collect(const void *a,const void *b,unsigned key){
    if(!zb_lock(&ca21_state))return;
    unsigned i=ca21_count;
    struct ca21_pack *q=&ca21_packets[i/CA21_TILE];
    struct ca21_planes *pair=&q->planes[i%CA21_TILE];
    memcpy(pair->top,a,1024);memcpy(pair->bottom,b,1024);
    unsigned n=ca21_valid(pair);
    if(n){
        for(unsigned j=0;j<i;j++)if(ca21_keys[j]==key &&
           !memcmp(&ca21_packets[j/CA21_TILE].planes[j%CA21_TILE],pair,sizeof(*pair))){
            ZB_SET(ca21_state,0);return;
        }
        q->tag=ca21_banks+1;q->index=i/CA21_TILE;
        ca21_keys[i]=key;
        ca21_batches[ca21_banks].mixed+=n;
        zf_over(a,b,(void *)ca21_ref[i],CA21_N);
        ca21_count++;ca21_sampled++;
    }
    ZB_SET(ca21_state,ca21_count==CA21_ROWS?2:0);
}
static inline bool ca21_blend(const void *a,const void *b,void *dst,unsigned n){
    if(!ZB_GET(zb_accel) || ZB_GET(ca21_bad))return false;
    unsigned key=ca21_hash(a,b);
    struct ca21_line *line=&ca21_lines[key>>22];
    if(ZB_GET(line->key)==key && zb_lock(&line->lock)){
        bool same=!memcmp(a,line->pair.top,1024) && !memcmp(b,line->pair.bottom,1024);
        if(same)memcpy(dst,line->result,1024);
        ZB_SET(line->lock,0);
        if(same){ZB_ADD(ca21_hits);return true;}
    }
    if((n&31u)!=7 || ZB_GET(zf_deadline))return false;
    unsigned limit=ZB_GET(zf_limit);
    unsigned group=limit==24?1:limit==44?2:limit==64?3:4;
    unsigned direct=12*group;
    bool now=(n&127u)==7 && ZB_GET(ca21_tried)<direct;
    bool collect=!ZB_GET(ca21_state) && ZB_GET(ca21_banks)<group*64;
    if((now || collect) && zf_candidate(a)){
        if(now && ca21_now(a,b,dst,direct))return true;
        if(collect)ca21_collect(a,b,key);
    }
    return false;
}
static void ca21_poll(void){
    unsigned state=ZB_GET(ca21_state);
    if(ZB_GET(ca21_bad) || state<2 || state>3)return;
    if(state==2){
        if(ZB_GET(zf_deadline))return;
        while(ca21_tx<CA21_TILES){
            if(ioctl(zd_fd,_IOW('H',47,struct ca21_pack),&ca21_packets[ca21_tx])){
                if(errno!=EINTR && errno!=EBUSY){ca21_fail=errno;ZB_SET(ca21_state,4);}
                return;
            }
            ca21_tx++;
        }
        ZB_SET(ca21_state,3);
        return;
    }
    struct ca21_batchlog *log=&ca21_batches[ca21_banks];
    while(ca21_rx<CA21_TILES/2){
        struct ca21_out *r=&ca21_answers[ca21_rx];
        if(ioctl(zd_fd,_IOR('H',48,struct ca21_out),r)){
            if(errno!=EAGAIN && errno!=EINTR){ca21_fail=errno;ZB_SET(ca21_state,4);}
            return;
        }
        if(!ca21_rx){log->seq=r->seq;log->frame=r->frame;log->sid=r->sid;}
        if(!r->seq || r->seq>900 || !r->frame || !r->sid || r->fence!=0x3800u+r->seq ||
           r->tag!=ca21_banks+1 || r->index!=ca21_rx || r->seq!=log->seq ||
           r->sid!=log->sid || r->frame!=log->frame ||
           (ca21_banks && r->seq<=ca21_batches[ca21_banks-1].seq) ||
           memcmp(r->output,ca21_ref+ca21_rx*CA21_TILE*2,sizeof(r->output))){
            ZB_ADD(ca21_bad);ZB_SET(ca21_state,4);return;
        }
        ca21_rx++;
    }
    /* Publish only after all 78 rows have passed. */
    for(unsigned i=0;i<CA21_ROWS;i++){
        unsigned key=ca21_keys[i];
        struct ca21_line *line=&ca21_lines[key>>22];
        if(zb_lock(&line->lock)){
            line->pair=ca21_packets[i/CA21_TILE].planes[i%CA21_TILE];
            memcpy(line->result,ca21_answers[i/(2*CA21_TILE)].output[i%(2*CA21_TILE)],1024);
            ZB_SET(line->key,key);ZB_SET(line->lock,0);
            ca21_ready++;
        }
    }
    ca21_tx=ca21_rx=ca21_count=0;
    unsigned done=ZB_ADD(ca21_banks)+1;
    ZB_SET(ca21_state,done==CA21_LIMIT?4:0);
}
static void ca21_dump(void){
    if(!zb_lock(&ca21_lock))return;
    for(unsigned i=0;i<ca21_tried;i++){
        struct ca21_event *e=&ca21_events[i];
        say("manet-z16f: CA21 live %u %u %u %u %u %u %u %llu %llu\n",
            e->tag,e->seq,e->fence,e->phase,e->mixed,e->used,e->err,
            (unsigned long long)e->first,(unsigned long long)e->last);
    }
    unsigned mixed=0;
    for(unsigned i=0;i<ca21_banks;i++){
        struct ca21_batchlog *b=&ca21_batches[i];
        mixed+=b->mixed;
        say("manet-z16f: CA21 bank %u %u %u %u %u\n",i+1,b->seq,b->frame,b->sid,b->mixed);
    }
    say("manet-z16f: CA21 user tried=%u used=%u banks=%u mixed=%u ready=%u hits=%u bad=%u err=%u served=%u total=%u sampled=%u state=%u\n",
        ca21_tried,ca21_used,ca21_banks,mixed,ca21_ready,ZB_GET(ca21_hits),ZB_GET(ca21_bad),
        ca21_fail,ZB_GET(ca21_served),ZB_GET(zb_attempts),ca21_sampled,ZB_GET(ca21_state));
    ZB_SET(ca21_lock,0);
}
