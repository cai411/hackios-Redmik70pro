/* Single producer submits copied spans, single board worker retires them.
 * State 0: no native command, 1: accepted, 2: retired, 3: stopped/failed. */
static unsigned z16_state,z16_final[3];
extern unsigned manet_z16_window;
extern int manet_z16_reader(void);
int manet_z16_control(const unsigned *,unsigned *);
int manet_z16_control(const unsigned *p,unsigned *reply)
{
    if(p[0]!=2 || p[1]>1 || p[2]!=828 || p[3]!=1792 || p[4]!=384 ||
       p[5]!=56 || p[6]!=900 || p[7]!=1 || !manet_z16_reader())return 0;
    if(p[1]){
        unsigned idle=0;
        if(__atomic_load_n(&manet_z16_window,__ATOMIC_ACQUIRE)!=1 ||
           !__atomic_compare_exchange_n(&z16_state,&idle,1,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))
            return 0;
        hakios_say("manet-z16k: armed queue=2 width=828 height=1792 atlas=384x56\n");
    }
    reply[0]=__atomic_load_n(&z16_state,__ATOMIC_ACQUIRE);
    if(reply[0]==2)memcpy(reply+1,z16_final,sizeof(z16_final));
    return reply[0]==1 || reply[0]==2;
}

struct z16_input *manet_z16_input(unsigned);
struct z16_input *manet_z16_input(unsigned seq)
{
    return seq && seq<=V_FRAMES ? &v_slots[(seq-1)&1].atlas : NULL;
}
void manet_z16_stats(unsigned,unsigned *);
void manet_z16_stats(unsigned seq,unsigned *out)
{
    if(seq && seq<=V_FRAMES)memcpy(out,v_slots[(seq-1)&1].counts,3*sizeof(unsigned));
}
void manet_z16_publish(unsigned);
void manet_z16_publish(unsigned seq)
{
    if(!seq || seq>V_FRAMES || seq!=__atomic_load_n(&v_request,__ATOMIC_RELAXED)+1)return;
    __atomic_store_n(&v_request,seq,__ATOMIC_RELEASE);
#ifndef B53_HOST
    thread_wakeup(&v_request);
#endif
}
