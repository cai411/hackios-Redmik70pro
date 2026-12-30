_Alignas(16384) static uint64_t empty_page[2048];
static vm_offset_t b5e_page;
static unsigned inject,attempts,flushes;
static bool b5e_held;
static bool b5e_alloc(void){
    b5e_page=(uintptr_t)empty_page;
    if(inject==2)empty_page[2047]=1;
    return inject!=1;
}
static uint64_t b5e_pa(void){
    if(inject==3)return 1ULL<<36;
    if(inject==4)return kvtophys(manet_pool.mem[8]);
    if(inject==5)return 4096;
    return 0x234560000ULL;
}
static void b5e_flush(void){++flushes;}
static void b5e_mock(volatile uint64_t *p,uint64_t v){
    assert(p==(volatile uint64_t *)(bank_words+0x2020/4));
    assert(flushes==1 && attempts<2 && v==(attempts ? 0 : b5e_pa()));
    assert(g[0x16000/4]==1 && stores==1 && s[0x814/4]==0x80000005 &&
           s[0xc14/4]==0x20000 && active==2 && !(bank_words[0x2000/4]&1));
    ++attempts;
    if(inject>=6 && (inject-6)%2==attempts-1){
        switch((inject-6)/2){
        case 0:return;
        case 1:v^=1ULL<<34;break;
        case 2:interrupt_fn(irq_cookie,711);break;
        case 3:s[0x48/4]=1;break;
        case 4:g[0x16000/4]=0;break;
        case 5:bank_words[0x2028/4]^=4096;break;
        case 6:empty_page[3]=1;break;
        case 7:s[0xc14/4]=2;break;
        case 8:bank_words[0x2000/4]|=1;break;
        case 9:bank_words[0x2058/4]|=2;break;
        }
    }
    *p=v;
}
static void b5e_verify(bool success){
    if(inject){
        assert(!success && b5e_held==(inject>=6));
        assert(attempts==(inject<6 ? 0 : 1+(inject-6)%2));
    }else if(success){
        assert(attempts==2 && !b5e_held && !bank_words[0x2020/4] && !bank_words[0x2024/4]);
    }
    attempts=flushes=0;b5e_held=false;
    memset(empty_page,0,sizeof(empty_page));
}
