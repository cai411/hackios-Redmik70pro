static unsigned n5;
static void b5_mock_write(volatile uint32_t *r,uint32_t v){
    const unsigned off[]={0x1808,0x1008,0x2010,0x2030};
    const uint32_t val[]={1,0x1f300,0x38011,0x80803520};
    assert(n5<4 && r==(n5<2?s:bank_words)+off[n5]/4 && v==val[n5] && active==2 && stores==1);
    assert(s[0x814/4]==0x80000005 && s[0xc14/4]==0x20000 && g[0x16000/4]==1 &&
           !(bank_words[0x2000/4]&1));
    ++n5;
    if(scenario>=56 && (scenario-56)%4==n5-1){
        switch((scenario-56)/4){
        case 0:return;
        case 1:*r=v^4;return;
        case 2:s[0x48/4]=0x400;break;
        case 3:bank_words[0x2058/4]=2;break;
        case 4:interrupt_fn(irq_cookie,711);break;
        case 5:bank_words[0x2038/4]^=8;break;
        case 6:bank_words[0x203c/4]^=0x20;break;
        case 7:bank_words[0x2020/4]^=4096;break;
        case 8:g[0x16000/4]=0;break;
        case 9:s[0xc14/4]=2;break;
        case 10:bank_words[0x2000/4]|=1;break;
        }
    }
    *r=v;
    if(n5==3 && !scenario)*r|=0x60;
    if(scenario<68 || scenario>=72)bank_words[0x2058/4]=s[0x1808/4]?0x400:0;
}
static void b5_verify(void){
    if(scenario>=56)assert(n5==1+(scenario-56)%4);
    else if(!scenario || scenario>=53)assert(n5==4 && s[0x1808/4]==1 && s[0x1008/4]==0x1f300 && !s[0x814/4]);
    else if(scenario==25 || scenario==29 || scenario==34)assert(n5==4);
    else assert(!n5);
    n5=0;
}
