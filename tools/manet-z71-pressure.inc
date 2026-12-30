    enum Pressure71 : unsigned { Invalid71,Slots71,Client71,Global71,Backing71,Other71,Trace71,Total71 };
    unsigned counts71[Total71];
    bool note71(Pressure71 kind){
        unsigned n=++counts71[kind];
        return n<=(kind==Trace71?12u:2u) || !(n&(n-1));
    }
    IOReturn fail71(Pressure71 kind,uint64_t requested,IOReturn rc){
        if(extended18 && note71(kind))
            IOLog("manet-z71: pressure kind=%u n=%u request=%llu local=%u global=%u slots=%u\n",
                (unsigned)kind,counts71[kind],(unsigned long long)requested,bytes18,
                __atomic_load_n(&z18_total,__ATOMIC_RELAXED),(unsigned)Z18_SLOTS);
        return rc;
    }
