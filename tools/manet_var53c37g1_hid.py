"""Retain early registration evidence until first UP and boost only the reader."""
def adjust(s):
    def sub(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    sub('static int probeFdG;',r"""#include <mach/mach.h>
#include <mach/thread_policy.h>
static touch_stats37 savedG[10];
static unsigned countG;
static int boostG;
static void submitG(int device){
    static bool submitted;
    if(submitted)return;
    submitted=true;
    for(unsigned i=0;i<countG;i++){
        if(ioctl(device,_IOW('H',38,touch_stats37),savedG[i])<0)
            say("manet-c30: reg_error=%d\n",errno);
    }
    say("manet-c30: priority37 rc=%d count=%u\n",boostG,countG);
}""")
    sub("probeFdG=dup(device);","")
    sub("if(probeFdG>=0)close(probeFdG);","")
    sub("if(probeFdG>=0 && attempt36){","if(countG<10 && attempt36){")
    sub(r"""if(ioctl(probeFdG,_IOW('H',38,touch_stats37),reg)<0)say("manet-c30: reg_error=%d\n",errno);""",
        "memcpy(savedG[countG++],reg,sizeof(reg));")
    sub('unsigned live37=0,discard37=0;',"""thread_precedence_policy_data_t prefG={.importance=16};
    boostG=thread_policy_set(pthread_mach_thread_np(pthread_self()),THREAD_PRECEDENCE_POLICY,
        (thread_policy_t)&prefG,THREAD_PRECEDENCE_POLICY_COUNT);
    if(boostG!=KERN_SUCCESS)pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE,0);
    unsigned live37=0,discard37=0;""")
    sub('raw37++;','raw37++;\n                if(reader36 && t.type==HAKIOS_TOUCH_UP)submitG(device);')
    return s
