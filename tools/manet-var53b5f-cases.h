static bool b5f_boot(struct b53_ro *p,struct b3_watch *w,struct b5_view *v)
{
    if(scenario)return true;
    static uint32_t bg[sizeof(g)/4],bs[4096],bc[4096],bh[18432];
    uint32_t *h=(uint32_t *)manet_pool.mem[7];
    memcpy(bg,g,sizeof(g));memcpy(bs,s,sizeof(s));memcpy(bc,bank_words,sizeof(bank_words));memcpy(bh,h,sizeof(bh));
    unsigned mask_before=masked;
    for(f_inj=0;f_inj<=20;f_inj++){
        f5_scm_status=f_inj==4?-1:0;
        f_released=f_bells=f_sync=0;
        f_bus[0]=8;f_bus[1]=3;
        struct b5f_state a={.p=p,.w=w,.g=g,.s=s,.cb=bank_words+0x2000/4,.bus=f_bus,.h=h,
            .root=kvtophys(manet_pool.mem[8])|(2ULL<<48)};
        f5_execute(&a,v);
        f5_finish(&a);
        if(f_inj && f_inj<=6)assert(!f_released && !f_bells && !a.ack);
        else {
            assert(f_released==1 && a.reset==(f_inj!=12));
            bool fw=f_inj!=7 && f_inj!=8 && f_inj!=17;
            assert(a.fw==fw && a.hfi==(fw && f_inj!=9) && f_bells==a.hfi);
            assert(a.ack==(a.hfi && f_inj!=10 && f_inj!=11 && f_inj!=18 && f_inj!=19));
            if(a.ack)assert(a.value==47 && h[28]==4);
            assert(a.removed==(f_inj!=8 && !(f_inj>=12 && f_inj<=17) && f_inj!=20));
            if(a.removed)assert(a.drained && f_sync==2 && s[0xc14/4]==0x20000 && !s[0x814/4] &&
               !bank_words[0x2000/4] && !bank_words[0x2024/4] && !bank_words[0x202c/4]);
        }
        w->latched=0;masked=mask_before;
        memcpy(g,bg,sizeof(g));memcpy(s,bs,sizeof(s));memcpy(bank_words,bc,sizeof(bank_words));memcpy(h,bh,sizeof(bh));
    }
    puts("b5f: 21 integrated boot scenarios, simulated FW_READY and GET_VALUE, fault exits checked");
    return true;
}
