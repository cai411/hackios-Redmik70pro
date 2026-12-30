from pathlib import Path
import sys
d=Path(sys.argv[1])
p=d/'manet-var53c24-inbox.h'
s=p.read_text()
a=s.index('/* 23 tiles')
b=s.index('static void c24_capture')
s=s[:a]+"""static unsigned skipped27,overwritten27,link27;
#ifndef B53_HOST
extern unsigned manet_link27;
/* Each batch publishes one immutable strip, never a live DMA pointer. */
static struct {unsigned frame,sid; uint32_t data[8][828];} strip27[8];
const uint32_t *manet_strip27(unsigned frame,unsigned sid,unsigned line);
const uint32_t *manet_strip27(unsigned frame,unsigned sid,unsigned line)
{
    if(!frame || !sid || line>=8)return NULL;
    for(unsigned i=0;i<8;i++)
        if(__atomic_load_n(&strip27[i].frame,__ATOMIC_ACQUIRE)==frame && strip27[i].sid==sid)
            return strip27[i].data[line];
    return NULL;
}
#endif
static void grid26(uint32_t *dst,const unsigned char *p,unsigned stride,unsigned y)
{
#ifndef B53_HOST
    y+=1680;
#endif
    memcpy(dst,p+(uint64_t)y*stride,3312);
}
"""+s[b:]
a=s.index('    unsigned expected=0;')
b=s.index('    q->start=',a)
s=s[:a]+"""    unsigned expected=0;
    if(!__atomic_compare_exchange_n(&q->state,&expected,1,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)){
        /* Full ring: replace only a published entry, never worker-owned data. */
        if(expected!=3 || !__atomic_compare_exchange_n(&q->state,&expected,1,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)){
            if(expected!=5)__atomic_fetch_add(&drop26,1,__ATOMIC_RELAXED);
            return;
        }
        __atomic_fetch_add(&overwritten27,1,__ATOMIC_RELAXED);
    }
"""+s[b:]
s=s.replace('thread_wakeup(&q->state);','thread_wakeup(&phase26);')
a=s.index('#ifndef B53_HOST',s.index('static bool c24_take'))
b=s.index('static void c24_release',a)
s=s[:a]+"""    for(unsigned n=0;;n++){
        unsigned newest=4;
        for(unsigned i=0;i<4;i++){
            unsigned ready=3;
            if(!__atomic_compare_exchange_n(&c26_fifo[i].state,&ready,4,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))continue;
            if(newest==4){newest=i;continue;}
            unsigned old=i;
            if(c26_fifo[i].frame>c26_fifo[newest].frame){old=newest;newest=i;}
            memset(c26_fifo[old].ref,0,sizeof(c26_fifo[old].ref));
            __atomic_store_n(&c26_fifo[old].state,0,__ATOMIC_RELEASE);
            skipped27++;
        }
        if(newest<4){c26_rd=newest;return true;}
#ifndef B53_HOST
        if(!c53_ready(a) || n>=(b==1?275u:60u))return false;
        assert_wait_timeout((event_t)&phase26,THREAD_UNINT,2,NSEC_PER_MSEC);
        thread_block(THREAD_CONTINUE_NULL);
#else
        (void)a;(void)n;
        return false;
#endif
    }
}
"""+s[b:]
# A producer may publish during a scan. Discard stragglers before issuing DMA.
s=s.replace('static unsigned skipped27','static unsigned last27,skipped27').replace('if(newest<4){c26_rd=newest;return true;}',"""if(newest<4){
            c26_rd=newest;
            if(c24.frame>last27){last27=c24.frame;return true;}
            memset(c24.ref,0,sizeof(c24.ref));
            __atomic_store_n(&c24.state,0,__ATOMIC_RELEASE);
            skipped27++;
            continue;
        }""")
p.write_text(s)
p=d/'manet-var53c22-pair.h'
s=p.read_text().replace('        c24_capture(frame,sid,p,stride);',"""        c24_capture(frame,sid,p,stride);
#ifndef B53_HOST
        c24_present(frame,sid);
#endif""")
p.write_text(s)
p=d/'manet-var53c20-worker.h'
s=p.read_text().replace('if((!first && c22_state(0)!=3)','if((!first && !link27 && c22_state(0)!=3)')
a=s.index('    for(unsigned i=0;i<2350')
b=s.index('        __atomic_store_n(&c25_window,0',a)
s=s[:a]+r"""    uint64_t limit=c22_now()+235000000000ULL;
    while(c22_now()<limit && c22_state(0)!=3){
        if(__atomic_load_n(&manet_link27,__ATOMIC_ACQUIRE)){link27=1;break;}
        assert_wait_timeout((event_t)&c24a_signal,THREAD_UNINT,10,NSEC_PER_MSEC);
        thread_block(THREAD_CONTINUE_NULL);
    }
    hakios_say("manet-gpu: c27 trigger=%u first=%u\n",link27,c22_state(0));
    if(!link27 && c22_state(0)!=3){
"""+s[b:]
p.write_text(s)
p=d/'manet-var53c23-batches.h'
s=p.read_text().replace('        if(live){\n            taken++;',"""        if(live){
#ifndef B53_HOST
            for(unsigned y=0;y<8;y++)
                memcpy(strip27[b-1].data[y],(const void *)(out[slot]+832*y),3312);
            strip27[b-1].sid=c24.sid;
            __atomic_store_n(&strip27[b-1].frame,c24.frame,__ATOMIC_RELEASE);
#endif
            taken++;""").replace('c26_rd&3u,c26_rd+1','c26_rd&3u,taken')
s=s.replace('    c24_close();',r"""    c24_close();
    hakios_say("manet-gpu: c27 skipped=%u overwritten=%u\n",skipped27,__atomic_load_n(&overwritten27,__ATOMIC_RELAXED));""")
p.write_text(s)
