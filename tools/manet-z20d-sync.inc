    // Keep the existing display phase through a late wake. Skip obsolete
    // deadlines rather than moving all future callbacks by the lateness.
    if(!fVSyncTime || fVSyncTime>now+period)fVSyncTime=now+period;
    else {
        fVSyncTime+=period;
        if(fVSyncTime<=now)fVSyncTime+=((now-fVSyncTime)/period+1)*period;
    }
    unsigned active=__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE);
    if(active>=2 && active<=9)
        thread_call_enter_delayed_with_leeway(fVSyncCall,NULL,fVSyncTime,0,THREAD_CALL_DELAY_SYS_CRITICAL);
    else thread_call_enter_delayed(fVSyncCall,fVSyncTime);
