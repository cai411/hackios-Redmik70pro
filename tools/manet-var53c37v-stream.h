/* One presenter owns requests and consumption. One GPU worker owns completions.
 * Never retain an IOSurface pointer. Retire each slot before reusing its storage. */
enum { V_W=256, V_H=32, V_WORDS=8192, V_FRAMES=40, V_X=286, V_Y=880 };
struct v_slot {
    unsigned frame, sid, ok, done;
    uint32_t bg[V_WORDS], result[V_WORDS];
};
static struct v_slot v_slots[2];
static unsigned v_enabled, v_request;
#ifndef B53_HOST
extern unsigned manet_phase37;
#endif

unsigned manet_v_begin(unsigned frame, unsigned sid, const uint8_t *pixels, unsigned stride);
unsigned manet_v_begin(unsigned frame, unsigned sid, const uint8_t *pixels, unsigned stride)
{
    if (!__atomic_load_n(&v_enabled,__ATOMIC_ACQUIRE)) return 0;
#ifndef B53_HOST
    if (__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE) != 3) return 0;
#endif
    unsigned seq = __atomic_load_n(&v_request,__ATOMIC_RELAXED)+1;
    if (seq > V_FRAMES || !frame || !sid || !pixels || stride < 3312) return 0;
    struct v_slot *slot = &v_slots[(seq-1)&1];
    if (__atomic_load_n(&slot->done,__ATOMIC_ACQUIRE) != (seq>2 ? seq-2 : 0)) return 0;
    slot->frame = frame;
    slot->sid = sid;
    slot->ok = 0;
    for (unsigned y=0; y<V_H; y++)
        memcpy(slot->bg+y*V_W, pixels+(size_t)(V_Y+y)*stride+V_X*4, V_W*4);
    __atomic_store_n(&v_request,seq,__ATOMIC_RELEASE);
#ifndef B53_HOST
    thread_wakeup(&v_request);
#endif
    return seq;
}

const uint32_t *manet_v_take(unsigned seq, unsigned frame, unsigned sid, const uint8_t *saved);
const uint32_t *manet_v_take(unsigned seq, unsigned frame, unsigned sid, const uint8_t *saved)
{
    if (!seq || seq>V_FRAMES) return NULL;
    struct v_slot *slot = &v_slots[(seq-1)&1];
#ifndef B53_HOST
    if (__atomic_load_n(&slot->done,__ATOMIC_ACQUIRE) != seq) {
        assert_wait_timeout((event_t)&slot->done,THREAD_UNINT,3,NSEC_PER_MSEC);
        if (__atomic_load_n(&slot->done,__ATOMIC_ACQUIRE) == seq) thread_wakeup(&slot->done);
        thread_block(THREAD_CONTINUE_NULL);
    }
#endif
    if (__atomic_load_n(&slot->done,__ATOMIC_ACQUIRE) != seq ||
        !slot->ok || slot->frame != frame || slot->sid != sid) return NULL;
    if (saved) {
        for (unsigned y=0; y<V_H; y++)
            if (memcmp(slot->bg+y*V_W,saved+(V_Y+y)*3312+V_X*4,V_W*4)) return NULL;
    }
    return slot->result;
}

static uint32_t v_dot(unsigned seq, unsigned x, unsigned y)
{
    int dx=(int)x-(int)(12+231*(seq-1)/(V_FRAMES-1)), dy=(int)y-16;
    unsigned d=(unsigned)(dx*dx+dy*dy);
    if (d>=144) return 0;
    unsigned alpha = d<100 ? 192 : (144-d)*192/44;
    return u_opacity(0xff48caffu,alpha);
}

static bool v_job(struct b5f_state *a, uint32_t *ring, unsigned *head,
                  volatile uint32_t *src, volatile uint32_t **dst, unsigned seq)
{
    unsigned index=(seq-1)&1, from=*head;
    struct v_slot *slot=&v_slots[index];
    if (from>8190-77 || __atomic_load_n(&slot->done,__ATOMIC_ACQUIRE)!=(seq>2?seq-2:0)) return false;
    volatile uint32_t *fg=src+index*16384, *out=dst[index];
    uint32_t hash=2166136261u;
    for (unsigned i=0;i<V_WORDS;i++) {
        fg[i]=v_dot(seq,i%V_W,i/V_W);
        out[i]=slot->bg[i];
        hash=(hash^slot->bg[i])*16777619u;
    }
    for (unsigned i=V_WORDS;i<V_WORDS+256;i++) {
        fg[i]=0xa5000000u+seq+i;
        out[i]=0xd5000000u+seq+i;
    }
    c30_sync(fg,V_WORDS+256);
    c30_sync(out,V_WORDS+256);
    uint32_t *p=ring+from;
    c29_cmd(p);
    p[14]=U_BLEND;
    p[31]=index ? 0x61168000u : 0x610d4000u;
    p[34]=V_W/16;
    p[44]=V_W|(V_H<<15);
    p[45]=0x610a0000u+index*65536;
    p[47]=(V_W*4)<<3;
    p[50]=(V_W-1)<<8;
    p[52]=(V_H-1)<<8;
    p[56]=((V_H-1)<<16)|(V_W-1);
    p[70]=p[13];p[71]=0;
    uint64_t kick=c22_now();
    if (!c33_kick(a,ring,from,from+72,0x3800+seq) || !c33_wait(a,from+77,0x3800+seq)) return false;
    *head=from+77;
    uint64_t retired=c22_now();
    c30_sync(fg,V_WORDS+256);
    c30_sync(out,V_WORDS+256);
    unsigned bad=0,guard=0,changed=0;
    uint32_t digest=2166136261u;
    for (unsigned i=0;i<V_WORDS;i++) {
        uint32_t pixel=out[i], dot=v_dot(seq,i%V_W,i/V_W);
        slot->result[i]=pixel;
        bad+=pixel!=u_over(dot,slot->bg[i]);
        changed+=pixel!=slot->bg[i];
        guard+=fg[i]!=dot;
        digest=(digest^pixel)*16777619u;
    }
    for (unsigned i=V_WORDS;i<V_WORDS+256;i++) {
        guard+=fg[i]!=0xa5000000u+seq+i;
        guard+=out[i]!=0xd5000000u+seq+i;
    }
    unsigned frame=slot->frame,sid=slot->sid;
    slot->ok=!bad && !guard && changed;
    uint64_t ready=c22_now();
    __atomic_store_n(&slot->done,seq,__ATOMIC_RELEASE);
#ifndef B53_HOST
    thread_wakeup(&slot->done);
#endif
    hakios_say("manet-c30: mixV n=%u f=%u sid=%u slot=%u fence=%u bg=%u out=%u changed=%u bad=%u guard=%u kick=%llu retired=%llu ready=%llu\n",
        seq,frame,sid,index,0x3800+seq,hash,digest,changed,bad,guard,
        (unsigned long long)kick,(unsigned long long)retired,(unsigned long long)ready);
    return !guard;
}

static bool v_run(struct b5f_state *a, uint32_t *ring, unsigned *head,
                  volatile uint32_t *src, volatile uint32_t **dst)
{
    unsigned completed=0;
    bool safe=true;
    /* Each service starts a new fence sequence after its predecessor retired. */
    __atomic_store_n(&v_request,0,__ATOMIC_RELAXED);
    for (unsigned i=0; i<2; i++) __atomic_store_n(&v_slots[i].done,0,__ATOMIC_RELAXED);
    __atomic_store_n(&v_enabled,1,__ATOMIC_RELEASE);
#ifndef B53_HOST
    uint64_t limit=c22_now()+6200000000ULL;
#endif
    while (completed<V_FRAMES) {
        unsigned seq=completed+1;
#ifdef B53_HOST
        static uint32_t image[V_Y+V_H][828];
        for(unsigned y=0;y<V_H;y++)for(unsigned x=0;x<V_W;x++)
            image[y+V_Y][x+V_X]=0xff000000u|((seq*99991u+y*256+x)&0xffffffu);
        assert(manet_v_begin(500+seq,11+(seq&1),(const uint8_t *)image,3312)==seq);
        assert(!manet_v_take(seq,500+seq,11+(seq&1),(const uint8_t *)image));
#else
        unsigned phase=__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE);
        if (c22_now()>=limit || !phase || phase>3) break;
        if (__atomic_load_n(&v_request,__ATOMIC_ACQUIRE)<seq) {
            assert_wait_timeout((event_t)&v_request,THREAD_UNINT,10,NSEC_PER_MSEC);
            if (__atomic_load_n(&v_request,__ATOMIC_ACQUIRE)>=seq) thread_wakeup(&v_request);
            thread_block(THREAD_CONTINUE_NULL);
            continue;
        }
#endif
        if (!v_job(a,ring,head,src,dst,seq)) {safe=false;break;}
#ifdef B53_HOST
        assert(manet_v_take(seq,500+seq,11+(seq&1),(const uint8_t *)image));
        assert(!manet_v_take(seq,499+seq,11+(seq&1),(const uint8_t *)image));
        assert(!manet_v_take(seq,500+seq,99,(const uint8_t *)image));
#endif
        completed++;
    }
    __atomic_store_n(&v_enabled,0,__ATOMIC_RELEASE);
    hakios_say("manet-c30: stopV completed=%u head=%u safe=%u\n",completed,*head,(unsigned)safe);
    return safe;
}
