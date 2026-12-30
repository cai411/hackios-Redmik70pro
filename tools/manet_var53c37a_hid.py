def gate(s):
    k='static void *\ninput_thread(__unused void *arg)'
    assert s.count(k)==1
    s=s.replace(k,"""static unsigned main37;
static void main_ready37(void *unused){
    (void)unused;
    __atomic_store_n(&main37,1u,__ATOMIC_RELEASE);
}
"""+k)
    k='sleep(3);                       /* let backboardd start its event server */'
    assert s.count(k)==1
    s=s.replace(k,r"""dispatch_async_f(dispatch_get_main_queue(),NULL,main_ready37);
    unsigned waited37=0;
    while(waited37<150 && !__atomic_load_n(&main37,__ATOMIC_ACQUIRE)){
        usleep(100000);
        waited37++;
    }
    sleep(3);
    say("manet-c30: gate37 ready=%u waits=%u\n",__atomic_load_n(&main37,__ATOMIC_ACQUIRE),waited37);""")
    return s
