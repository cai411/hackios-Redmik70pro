from pathlib import Path
import sys
d=Path(sys.argv[1])
def edit(name,changes):
    p=d/('manet-var53'+name+'.h')
    s=p.read_text()
    for a,b in changes:
        assert s.count(a)==1,a
        s=s.replace(a,b)
    p.write_text(s)

edit('c20-worker',[
('static void c20_start(void)', '''/* Same kernel image, BSD board TU lacks MACH_KERNEL_PRIVATE declarations.
 * Checked against this build's osfmk/kern/thread.h and sched.h. */
extern kern_return_t kernel_thread_start_priority(thread_continue_t,void *,integer_t,thread_t *);
static void c20_start(void)'''),
('kernel_thread_start(c20_worker,NULL,&thread)','kernel_thread_start_priority(c20_worker,NULL,82,&thread)')])
edit('c24-inbox',[
('static struct c24_inbox c26_fifo[4];',"""static struct c24_inbox c26_fifo[4];
static bool c31_reuse(const struct c24_inbox *q);"""),
('    expected=1;\n    if(!__atomic_compare_exchange_n(&q->state',"""    if(q->band && c31_reuse(q)){
        memset(q->ref,0,sizeof(q->ref));
        expected=1;
        (void)__atomic_compare_exchange_n(&q->state,&expected,0,false,__ATOMIC_RELEASE,__ATOMIC_RELAXED);
        return;
    }
    expected=1;
    if(!__atomic_compare_exchange_n(&q->state"""),
('n>=(b==1?275u:60u)','n>=(b==1?550u:b==9?300u:120u)'),
('assert_wait_timeout((event_t)&phase26,THREAD_UNINT,2,NSEC_PER_MSEC);',"""assert_wait_timeout((event_t)&phase26,THREAD_UNINT,1,NSEC_PER_MSEC);
        /* A publish before arming the wait must not cost a scheduler tick. */
        for(unsigned i=0;i<4;i++){
            if(__atomic_load_n(&c26_fifo[i].state,__ATOMIC_ACQUIRE)==3){
                thread_wakeup(&phase26);
                break;
            }
        }""")])
edit('c23-batches',[
('    unsigned lock,frame,sid,group,mask[4];',"""    unsigned lock,frame,sid,group,mask[4],original,reuses,usable;
    uint32_t input[56][828];"""),
('unsigned manet_row30(unsigned,unsigned,unsigned,uint32_t *);',r"""static unsigned c31_latest;
static bool c31_reuse(const struct c24_inbox *q)
{
    unsigned idx=__atomic_load_n(&c31_latest,__ATOMIC_ACQUIRE);
    if(!idx || !q->sid || !q->band || q->band>32)return false;
    struct c30_view *v=&c30_view[idx-1];
    unsigned zero=0;
    if(!__atomic_compare_exchange_n(&v->lock,&zero,C30_BUSY,false,__ATOMIC_ACQUIRE,__ATOMIC_RELAXED))return false;
    bool match=v->usable && v->original && v->frame<q->frame && v->reuses<3 &&
        v->group+1==q->band && !memcmp(v->input,q->ref,sizeof(v->input));
    unsigned original=v->original,used=v->usable;
    if(match){
        v->frame=q->frame;
        v->sid=q->sid;
        v->reuses++;
    }
    __atomic_store_n(&v->lock,0,__ATOMIC_RELEASE);
    if(match)hakios_say("manet-gpu: c31 hit=%u sid=%u group=%u original=%u valid=%u ns=%llu\n",
        q->frame,q->sid,q->band-1,original,used,(unsigned long long)(c22_now()-q->start));
    return match;
}
unsigned manet_row30(unsigned,unsigned,unsigned,uint32_t *);"""),
('    __atomic_store_n(&adaptive29,1,__ATOMIC_RELEASE);',"""    __atomic_store_n(&c31_latest,0,__ATOMIC_RELEASE);
    __atomic_store_n(&adaptive29,1,__ATOMIC_RELEASE);"""),
('        view->sid=sid;view->group=group;view->frame=frame;',"""        if(b)memcpy(view->input,c24.ref,sizeof(view->input));
        view->original=frame;view->usable=valid;view->reuses=0;
        view->sid=sid;view->group=group;view->frame=frame;"""),
('        uint64_t end=c22_now();\n        hakios_say("manet-gpu: c30 b=',r"""        if(b && b<C29_N)__atomic_store_n(&c31_latest,(b&1)+1,__ATOMIC_RELEASE);
        uint64_t end=c22_now();
        if(b)hakios_say("manet-gpu: c31 fresh=%u capture=%llu queue=%llu\n",frame,
            (unsigned long long)(c24.present-c24.start),(unsigned long long)(start-c24.present));
        hakios_say("manet-gpu: c30 b="""),
('    __atomic_store_n(&adaptive29,0,__ATOMIC_RELEASE);',"""    __atomic_store_n(&adaptive29,0,__ATOMIC_RELEASE);
    __atomic_store_n(&c31_latest,0,__ATOMIC_RELEASE);""")])
