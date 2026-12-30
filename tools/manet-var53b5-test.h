static unsigned n5;
static void b5_mock_write(volatile uint32_t *r,uint32_t v){
    static const unsigned order[]={0,1,2,3,3,2,1,0};
    static const uint32_t target[]={1,0x1f300,0x38011,0x80803520};
    volatile uint32_t *regs[]={s+0x1808/4,s+0x1008/4,bank_words+0x2010/4,bank_words+0x2030/4};
    unsigned i=0;
    while(i<4 && regs[i]!=r)i++;
    assert(i<4 && active==2 && stores==1 && s[0x814/4]==0x80000005 &&
        s[0xc14/4]==0x20000 && g[0x16000/4]==1 && !(bank_words[0x2000/4]&1));
    if(scenario==0)assert(n5<8 && i==order[n5] && v==(n5<4?target[i]:0));
    ++n5;
    if(scenario==55+n5)return;
    *r=v;
    if(scenario==63+n5)*r^=4;
    if(scenario==72 && n5==3)*r|=0x60;
    if(scenario==73 && i==1)bank_words[0x2020/4]^=4096;
    if(scenario==74 && i==1)bank_words[0x2030/4]^=0x800;
    if(scenario==75 && n5==2)interrupt_fn(irq_cookie,711);
    if(scenario==76 && n5==2)bank_words[0x2058/4]=1;
    if(scenario==77 && n5==2)g[0x16000/4]=0;
    if(scenario==78 && n5==2)s[0xc14/4]=2;
    if(scenario==79 && n5==2)bank_words[0x2000/4]|=1;
    if(scenario==80 && n5==3)bank_words[0x2020/4]^=4096;
}
static void b5_verify(void){
    if(!scenario || (scenario>=72 && scenario<=74)){
        assert(n5==8 && !s[0x1808/4] && !s[0x1008/4] && !bank_words[0x2010/4] &&
            !bank_words[0x2030/4] && bank_words[0x2020/4]==4096);
    }
    if(scenario>=56 && scenario<=59)assert(n5==2*(scenario-55)-1);
    if(scenario>=60 && scenario<=63)assert(n5==scenario-55);
    if(scenario>=64 && scenario<=71)assert(n5==scenario-63);
    if(scenario>=75 && scenario<=79)assert(n5==2);
    n5=0;
}
