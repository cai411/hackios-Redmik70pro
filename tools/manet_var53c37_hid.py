"""Batched reader. Only coalesce interior positions of long runs, retaining endpoints."""
def batch(s):
    def sub(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    sub('for (;;) {\n\t\tssize_t got = read(device, &t, sizeof(t));',"""struct hakios_touch records37[16];
    unsigned raw37=0,merged37=0,wake37=0,sent37=0,max37=0,late37=0;
    uint64_t lag37=0,peak37=0;
    for (;;) {
        ssize_t got = read(device, records37, sizeof(records37));""")
    sub('if (got != (ssize_t)sizeof(t)) {','if (got<=0 || got%(ssize_t)sizeof(t)) {')
    sub('if (t.type > HAKIOS_TOUCH_UP) {',"""unsigned nr37=(unsigned)got/sizeof(t);
        if(nr37>max37)max37=nr37;
        for(unsigned j=0;j<nr37;j++){
            t=records37[j];
            if(t.type<=HAKIOS_TOUCH_UP){
                raw37++;
                uint64_t lag=read_at>=t.time?read_at-t.time:0;
                lag37+=lag;
                if(lag>peak37)peak37=lag;
                if(lag>1200000)late37++;
                if(j && j+1<nr37 && t.type==HAKIOS_TOUCH_MOVE &&
                   records37[j-1].type==t.type && records37[j+1].type==t.type &&
                   records37[j-1].finger==t.finger && records37[j+1].finger==t.finger){
                    merged37++;
                    continue;
                }
            }
        if (t.type > HAKIOS_TOUCH_UP) {""")
    sub('waking |= 1u << (t.finger & 31);','wake37++;\n            waking |= 1u << (t.finger & 31);')
    sub('if (waking & (1u << (t.finger & 31))) {','if (waking & (1u << (t.finger & 31))) {\n            wake37++;')
    sub('send_touch_locked(screen, &t, read_at);','send_touch_locked(screen, &t, read_at);\n            sent37++;')
    sub('\n\t}\n}\n\n/*\n * Boot-arg taps=1:',r'''
            if(t.type==HAKIOS_TOUCH_UP)
                say("manet-c30: hid37 raw=%u merged=%u wake=%u passed=%u max=%u late=%u sum=%llu peak=%llu\n",
                    raw37,merged37,wake37,sent37,max37,late37,(unsigned long long)lag37,(unsigned long long)peak37);
        }
    }
}

/*
 * Boot-arg taps=1:''')
    return s